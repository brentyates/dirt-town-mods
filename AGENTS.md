# Project context for local and cloud sessions

- Work directly on main in both local and cloud sessions. Commit and push to main. Keep one current build per vehicle with all features together, including changes awaiting in-game testing. Do not create branches or alternate packages. Use Git history for rollback and preserve other contributors’ work.
- Work on the Prairie Cut PS14 scraper and Prairie Line G14 grader as a fleet. Check every technique or defect for both. Put applicable shared grade logic in src/grade_core.luau. Keep physical mechanisms specific to the actual machine. Read docs/engineering.md.
- Keep the appearance low-poly with believable proportions and real pivots. Preserve normal power, capacities, hydraulic rates and the challenge of the game. The reference is construction and road maintenance in Saskatchewan and Alberta.
- Prefer simple dozer-style native grade matching and clear static descriptions. No extra layer menus on the machines. Allow manual takeover. Never edit grade sticks or player saves as a side effect.
- The scraper trunnion valve is inverted relative to the grader. Keep manual and automatic ejection in the same PS14 controller. The Mac game's terrain measurement is unverified. Preserve vehicle IDs.
- Other authors' mods are for study only. Do not import their code, meshes, sounds, downloaded packages or external game tools into this repo. Keep profiles, logs and credentials local.
- Use python3 verify.py before handing off changes. It rebuilds and tests the archives. Edit source files rather than generated ZIPs. Report game testing separately from offline simulations. Cloud sessions cannot inspect the Mac installation.
- At handoff record important results and outstanding issues in docs. Keep scope focused and the working tree easy to review.
