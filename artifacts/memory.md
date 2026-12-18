# memory

Verified lessons the code and git do not show. This project only.

- Trigger: stack check chained as `<stack_checker> . | head -1 && git commit ... && git push`. Cause: the pipe
  returns head's exit code, so REVISE (rc 1, 3 majors from T-37 placed above problem fixes) was pushed as `896bfeb`
  on 2026-11-23. Evidence: commit `896bfeb` (2026-11-23). Repair: run the checker alone, capture `rc=$?`, push only on rc 0 (fixed in the next commit).
  Scope: every gate run before a commit in this repo.
