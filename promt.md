Fix only the whitespace issues reported by `git diff --check`.

1. Remove trailing whitespace from `backend/app/analysis/recommendation.py` around lines 69 and 100.
2. Remove unnecessary extra blank lines at EOF in:
   - `frontend/src/components/AIUnavailableBanner.jsx`
   - `frontend/src/components/DiffView.jsx`
3. Preserve all code logic and functionality.
4. Do not modify `.env`, `frontend/.env.test`, or any other files.
5. Do not run Git staging, commit, push, reset, or cleanup commands.

After fixing, report the exact files changed.