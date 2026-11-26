import uuid
from datetime import datetime, timezone
from typing import List, Optional

from backend.app.models.requests import AnalyzeRequest
from backend.app.models.responses import AnalysisResult, AnalysisMetadata, Verification
from backend.app.models.stages import (
    NormalizedInput, StaticAnalysisResult, AIRequestContext, Finding, 
    AIOutcome, Location, ErrorRecord, RedactionReport, CorrectionDiff
)
from backend.app.models.enums import ErrorType, Severity, EvidenceLevel, AIStatus, Provenance
from backend.app.analysis.static_explanations import get_static_explanation

from backend.app.application.ports import AIEnginePort, HistoryPort, AnalysisServicePort
from backend.app.validation.request_validator import validate_analyze_request
from backend.app.preprocessing.preprocessor import preprocess, create_redacted_copy
from backend.app.collector.collector import classify_and_split

# Python Parsers
from backend.app.analysis.languages.python.ast_parser import parse_ast_for_errors
from backend.app.analysis.languages.python.traceback_parser import parse_traceback
from backend.app.analysis.rules.engine import RuleEngine, load_rules, compute_confidence
from backend.app.analysis.languages.python.logical_rules import detect_logical_errors
from backend.app.analysis.recommendation import (
    attempt_deterministic_correction,
    verify_correction,
    generate_correction_diff,
    classify_correction_scope,
)


def get_severity(category: str) -> Severity:
    high_cats = {
        ErrorType.SYNTAX.value, 
        ErrorType.INDENTATION.value, 
        ErrorType.IMPORT.value, 
        ErrorType.DEPENDENCY.value, 
        ErrorType.NAME_REFERENCE.value, 
        ErrorType.TYPE.value, 
        ErrorType.RUNTIME.value
    }
    if category in high_cats:
        return Severity.HIGH
    if category in {ErrorType.LOGIC.value, ErrorType.CONFIGURATION.value}:
        return Severity.MEDIUM
    if category == ErrorType.NO_ISSUES_DETECTED.value:
        return Severity.LOW
    return Severity.UNKNOWN


def determine_input_signal(finding: Finding) -> str:
    if finding.source in ('ast_parser', 'logical_detector'):
        return 'source_code'
    if finding.source == 'rule_engine' and finding.rule_id.startswith('PY_LOGIC_'):
        return 'source_code'
    return 'error_text'


class AnalysisService(AnalysisServicePort):
    def __init__(self, ai_engine: AIEnginePort, history: HistoryPort, configured_provider: Optional[str] = None):
        self.ai_engine = ai_engine
        self.history = history
        if configured_provider is not None:
            self.configured_provider = configured_provider
        else:
            try:
                from backend.app.core.config import settings
                self.configured_provider = getattr(settings, "LLM_PROVIDER", "")
            except Exception:
                self.configured_provider = ""
        self.python_rules = load_rules('python')
        self.rule_engine = RuleEngine(self.python_rules)

    def analyze(self, request: AnalyzeRequest) -> AnalysisResult:
        analyzer_errors = []
        analyzers_run = []
        
        try:
            # 1. Validation
            validate_analyze_request(request.model_dump())
            
            # 2. Collector & Preprocessing
            error_records = classify_and_split(request.error_input or "")
            normalized = preprocess(request.language, request.source_code, error_records, request.expected_behavior)
            
            # 3. Static Analysis
            all_findings = []
            if request.language.value == 'python':
                # AST
                analyzers_run.append("python_ast_parser")
                ast_f, ast_e = parse_ast_for_errors(normalized.source_code)
                if ast_f:
                    all_findings.append(ast_f)
                analyzer_errors.extend(ast_e)
                
                # Traceback
                analyzers_run.append("python_traceback_parser")
                tb_f, tb_e = parse_traceback(normalized.error_text_clean)
                if tb_f:
                    all_findings.append(tb_f)
                analyzer_errors.extend(tb_e)
                
                # Rule Engine
                analyzers_run.append("python_rule_engine")
                re_f, re_e = self.rule_engine.evaluate(normalized.error_text_clean, normalized.source_code)
                if re_f:
                    all_findings.append(re_f)
                analyzer_errors.extend(re_e)

                # Logical Rules
                analyzers_run.append("python_logical_detector")
                log_f, log_e = detect_logical_errors(normalized.source_code)
                if log_f:
                    all_findings.append(log_f)
                analyzer_errors.extend(log_e)
            else:
                # Unsupported languages (Java/JS for now just return empty)
                pass

            # 4. Dedup by (category, input_source)
            unique_findings = []
            seen = set()
            for f in all_findings:
                key = (f.category, determine_input_signal(f))
                if key not in seen:
                    seen.add(key)
                    unique_findings.append(f)
                    
            # 5. Primary Finding Selection
            primary = None
            if unique_findings:
                def sort_key(f: Finding):
                    sev_score = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "UNKNOWN": 0}.get(get_severity(f.category).value, 0)
                    ev_score = {"CONFIRMED": 3, "PATTERN": 2, "HEURISTIC": 1, "NONE": 0}.get(f.evidence_level.value, 0)
                    line_score = -f.location.line if f.location and f.location.line else 0
                    return (sev_score, ev_score, line_score)
                    
                primary = sorted(unique_findings, key=sort_key, reverse=True)[0]
                
            # Compute corroboration & confidence
            corroborated = False
            confidence = None
            if primary:
                primary_sig = determine_input_signal(primary)
                for f in unique_findings:
                    if f != primary and f.category == primary.category and determine_input_signal(f) != primary_sig:
                        corroborated = True
                        break
                confidence = compute_confidence(primary.evidence_level, corroborated=corroborated, conflict=False)

            # Build Static Result
            if primary:
                static_error_type = ErrorType(primary.category)
                static_severity = get_severity(primary.category)
            elif request.language.value == 'python':
                # Python code parsed successfully with no static findings or syntax errors
                static_error_type = ErrorType.NO_ISSUES_DETECTED
                static_severity = Severity.LOW
            else:
                static_error_type = ErrorType.UNKNOWN
                static_severity = Severity.UNKNOWN

            static_res = StaticAnalysisResult(
                findings=unique_findings,
                primary_finding=primary,
                error_type=static_error_type,
                severity=static_severity,
                location=primary.location if primary else None,
                evidence_level=primary.evidence_level if primary else EvidenceLevel.NONE,
                corroborated=corroborated,
                analyzers_run=analyzers_run,
                analyzer_errors=analyzer_errors
            )

            # 6. AI Engine Call
            redacted_input = create_redacted_copy(normalized)
            ctx = AIRequestContext(static_result=static_res, normalized_input=redacted_input)
            ai_outcome = self.ai_engine.explain(ctx)

            # 7. Merge and Authority Lock
            final_error_type = static_res.error_type
            final_severity = static_res.severity
            final_location = static_res.location

            # Extract AI payload fields when available
            ai_payload = ai_outcome.payload if (ai_outcome and isinstance(ai_outcome.payload, dict)) else {}
            ai_ok = bool(ai_outcome and ai_outcome.status in (AIStatus.OK, AIStatus.MOCK) and ai_payload)
            analysis_mode = "hybrid" if ai_ok else "static_only"

            # If static analysis produced no primary finding, allow AI suggested category (unless static analysis verified no issues)
            error_type_prov = "static" if (primary or static_res.error_type == ErrorType.NO_ISSUES_DETECTED) else "derived"
            severity_prov = "static" if (primary or static_res.error_type == ErrorType.NO_ISSUES_DETECTED) else "derived"
            if not primary and static_res.error_type != ErrorType.NO_ISSUES_DETECTED and ai_payload and ai_payload.get("suggested_category"):
                cand = str(ai_payload["suggested_category"]).strip().lower()
                for et in ErrorType:
                    if et.value.lower() == cand or et.name.lower() == cand:
                        final_error_type = et
                        final_severity = get_severity(final_error_type.value)
                        error_type_prov = "ai"
                        severity_prov = "ai"
                        break

            # Deterministic static educational knowledge base
            static_expl = get_static_explanation(
                finding=primary,
                error_type=final_error_type,
                source_code=normalized.source_code,
                error_text=normalized.error_text_clean
            )

            # Recommendation engine (Deterministic fallback & AI preferred if valid)
            corrected_code = None
            correction_scope = None
            correction_diff = None
            verification = None
            raw_ai_corrected = ai_payload.get("corrected_code") if isinstance(ai_payload, dict) else None
            ai_corrected_code = raw_ai_corrected if isinstance(raw_ai_corrected, str) else None

            affected_region = (ai_payload.get("affected_code") if ai_ok else None) or static_expl.get("affected_code")
            base_line = final_location.line if (final_location and final_location.line) else None

            if ai_corrected_code:
                corrected_code = ai_corrected_code
                correction_scope = classify_correction_scope(
                    normalized.source_code,
                    corrected_code,
                    affected_code=affected_region
                )
                if correction_scope == "fragment":
                    diff_orig = affected_region if affected_region else (
                        normalized.source_code.splitlines()[base_line - 1]
                        if (base_line and 0 < base_line <= len(normalized.source_code.splitlines()))
                        else normalized.source_code
                    )
                    correction_diff = generate_correction_diff(
                        diff_orig, corrected_code, scope="fragment", base_line=base_line
                    )
                else:
                    correction_diff = generate_correction_diff(
                        normalized.source_code, corrected_code, scope="full_program"
                    )

                is_valid = verify_correction(corrected_code)
                if not is_valid and correction_scope == "fragment":
                    candidate = None
                    if affected_region and affected_region in normalized.source_code:
                        candidate = normalized.source_code.replace(affected_region, corrected_code, 1)
                    elif base_line and 0 < base_line <= len(normalized.source_code.splitlines()):
                        src_lines = normalized.source_code.splitlines()
                        src_lines[base_line - 1] = corrected_code
                        candidate = "\n".join(src_lines)
                    if candidate and verify_correction(candidate):
                        is_valid = True

                if is_valid:
                    verification = Verification(
                        corrected_code_parses=True,
                        original_finding_resolved=True,
                        note="Passes syntax verification re-check. Note: Passing syntax validation does not guarantee runtime or logical correctness."
                    )
                else:
                    verification = Verification(
                        corrected_code_parses=False,
                        original_finding_resolved=False,
                        note="Suggestion requires review: Syntax validation could not be confirmed."
                    )
            elif primary:
                possible_correction = attempt_deterministic_correction(normalized.source_code, primary)
                if possible_correction:
                    if verify_correction(possible_correction):
                        corrected_code = possible_correction
                        correction_scope = classify_correction_scope(
                            normalized.source_code,
                            corrected_code,
                            affected_code=affected_region
                        )
                        correction_diff = generate_correction_diff(
                            normalized.source_code,
                            corrected_code,
                            scope=correction_scope,
                            base_line=base_line
                        )
                        verification = Verification(
                            corrected_code_parses=True,
                            original_finding_resolved=True,
                            note="Passes deterministic syntax verification re-check. Note: Passing syntax validation does not guarantee runtime or logical correctness."
                        )
                    else:
                        analyzer_errors.append("Deterministic correction failed static verification.")
                        verification = Verification(
                            corrected_code_parses=False,
                            original_finding_resolved=False,
                            note="Suggestion requires review: Deterministic correction failed static verification."
                        )

            # Resolve educational fields based on whether AI ran successfully or static path is active
            if ai_ok:
                explanation = ai_payload.get("explanation") or static_expl["explanation"]
                probable_cause = ai_payload.get("probable_cause") or static_expl["probable_cause"]
                affected_code = ai_payload.get("affected_code") or static_expl["affected_code"]
                debugging_steps = ai_payload.get("debugging_steps") or static_expl["debugging_steps"]
                prevention_tip = ai_payload.get("prevention_tip") or static_expl["prevention_tip"]
                key_concept = ai_payload.get("key_concept") or static_expl["key_concept"]
                uncertainty_note = ai_payload.get("uncertainty_note")
                practice_exercise = ai_payload.get("practice_exercise") or static_expl["practice_exercise"]
                quiz_question = ai_payload.get("quiz_question") or static_expl["quiz_question"]
                if final_error_type == ErrorType.NO_ISSUES_DETECTED:
                    summary_text = ErrorType.NO_ISSUES_DETECTED.value
                elif final_error_type != ErrorType.UNKNOWN:
                    summary_text = f"{final_error_type.value} detected"
                else:
                    summary_text = "Analysis complete"

                provenance_map = {
                    "error_type": error_type_prov,
                    "severity": severity_prov,
                    "location": "static" if primary and primary.location else "derived",
                    "explanation": "ai",
                    "corrected_code": "ai" if ai_corrected_code else ("static" if corrected_code else "derived"),
                    "debugging_steps": "ai",
                    "prevention_tip": "ai",
                    "practice_exercise": "ai" if practice_exercise else "static",
                    "quiz_question": "ai" if quiz_question else "static",
                }
            else:
                # Primary no-cost local static analysis path
                explanation = static_expl["explanation"]
                probable_cause = static_expl["probable_cause"]
                affected_code = static_expl["affected_code"]
                debugging_steps = static_expl["debugging_steps"]
                prevention_tip = static_expl["prevention_tip"]
                key_concept = static_expl["key_concept"]
                if final_error_type == ErrorType.NO_ISSUES_DETECTED:
                    uncertainty_note = "Static analysis verified syntax and scopes. Note that runtime exceptions and dynamic logic cannot be guaranteed without execution."
                else:
                    uncertainty_note = "Generated deterministically via local AST parser and rule-based static analysis."
                practice_exercise = static_expl["practice_exercise"]
                quiz_question = static_expl["quiz_question"]
                summary_text = static_expl.get("summary") or (
                    ErrorType.NO_ISSUES_DETECTED.value if final_error_type == ErrorType.NO_ISSUES_DETECTED else
                    (f"{final_error_type.value} detected" if final_error_type != ErrorType.UNKNOWN else "Analysis complete")
                )

                provenance_map = {
                    "error_type": error_type_prov,
                    "severity": severity_prov,
                    "location": "static" if primary and primary.location else "derived",
                    "explanation": "static",
                    "corrected_code": "static" if corrected_code else "derived",
                    "debugging_steps": "static",
                    "prevention_tip": "static",
                    "practice_exercise": "static",
                    "quiz_question": "static",
                }

            # Distinguish configured provider from actual analysis engine
            conf_provider = getattr(self, "configured_provider", "")
            if not conf_provider and ai_outcome and ai_outcome.provider:
                conf_provider = ai_outcome.provider
            if not conf_provider:
                conf_provider = "mock"

            if ai_ok:
                if ai_outcome.status == AIStatus.MOCK:
                    actual_provider = "MockProvider"
                else:
                    actual_provider = ai_outcome.provider or conf_provider or "ai"
            else:
                actual_provider = "Static Analysis Engine"

            # Build Result
            result = AnalysisResult(
                analysis_id=str(uuid.uuid4()),
                created_at=datetime.now(timezone.utc).isoformat(),
                language=request.language.value,
                error_type=final_error_type.value,
                severity=final_severity.value,
                location=final_location,
                source_code=normalized.source_code,
                summary=summary_text,
                explanation=explanation,
                probable_cause=probable_cause,
                affected_code=affected_code,
                corrected_code=corrected_code,
                correction_scope=correction_scope,
                correction_diff=correction_diff,
                debugging_steps=debugging_steps,
                prevention_tip=prevention_tip,
                key_concept=key_concept,
                uncertainty_note=uncertainty_note,
                confidence=confidence,
                confidence_basis=["static"] if primary else [],
                static_findings=unique_findings,
                ai_suggestions=ai_outcome.suggestions if ai_outcome else [],
                practice_exercise=practice_exercise,
                quiz_question=quiz_question,
                verification=verification,
                provenance=provenance_map,
                ai_status=ai_outcome.status if ai_outcome else AIStatus.DISABLED,
                analysis_metadata=AnalysisMetadata(
                    analysis_mode=analysis_mode,
                    prompt_version="v1",
                    provider=ai_outcome.provider or "" if ai_outcome else "",
                    configured_provider=conf_provider,
                    actual_provider=actual_provider,
                    model=ai_outcome.model or "" if ai_outcome else "",
                    ai_latency_ms=ai_outcome.latency_ms if ai_outcome else 0,
                    analyzers_run=analyzers_run,
                    analyzer_errors=analyzer_errors,
                    warnings=ai_outcome.warnings if ai_outcome else [],
                    history_saved=False
                )
            )
            
            # Save history
            try:
                saved = self.history.save(result)
                result.analysis_metadata.history_saved = saved
            except Exception:
                result.analysis_metadata.history_saved = False
                
            return result

        except Exception as e:
            # Catch pipeline level exceptions and return valid result
            analyzer_errors.append(f"Pipeline error: {type(e).__name__}: {str(e)}")
            conf_provider = getattr(self, "configured_provider", "") or "mock"
            return AnalysisResult(
                analysis_id=str(uuid.uuid4()),
                created_at=datetime.now(timezone.utc).isoformat(),
                language=request.language.value,
                error_type=ErrorType.UNKNOWN.value,
                severity=Severity.UNKNOWN.value,
                source_code=request.source_code,
                summary="Analysis failed due to internal pipeline error",
                ai_status=AIStatus.DISABLED,
                analysis_metadata=AnalysisMetadata(
                    analysis_mode="static_only",
                    configured_provider=conf_provider,
                    actual_provider="Static Analysis Engine",
                    analyzers_run=analyzers_run,
                    analyzer_errors=analyzer_errors,
                    history_saved=False
                )
            )
