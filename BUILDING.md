<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:0669695ba95a153f1f683fed6804939a873ec45acbe85275e8a36c268e62a13d -->

# Windows test build

The workflow builds the supplied [Supremacy source](https://github.com/simv0lofficial/supremacy-12.04.2018) at revision `05f689fee7aa08d7416b4cc7e3f838aa0869536d`, applying this repository’s patches. It runs helper tests and compiles Release x86 using Visual Studio 2022.

1. Commit and push the changes on task branch `coderabbit/csgo-practice-visuals/cf4aed1e`.
2. Open **Actions → Windows x86 test build**, and select the run for that push.
3. If the run succeeds, download the `supremacy-2018-win32-test` artifact. Share the run log if it fails.

The `visual extras` menu adds weapon chams, a flat option for the existing local chams, and a nearby grenade warning. The warning uses proximity and does not predict grenade trajectories or account for cover. The patch also corrects standing resolver feedback and guards prediction against invalid timing and low-speed inputs.

This remains a test build: game behavior has not been validated, the requested twist resolver and anti-aim are not implemented, and no performance comparison with the original has been established.


<!-- /coderabbit-ai-generated:v1 -->
