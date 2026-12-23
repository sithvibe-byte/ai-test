<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:0669695ba95a153f1f683fed6804939a873ec45acbe85275e8a36c268e62a13d -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:861f553bc069a9610a54f43183ab2fb6793a40e34a9b872de18ed394254a1c1d -->

# Windows test build

The workflow builds the supplied [Supremacy source](https://github.com/simv0lofficial/supremacy-12.04.2018) at revision `05f689fee7aa08d7416b4cc7e3f838aa0869536d`, applying this repository’s patches. It runs helper tests and compiles Release x86 using Visual Studio 2022.

1. Commit and push the changes on task branch `coderabbit/csgo-practice-visuals/cf4aed1e`.
2. Open **Actions → Windows x86 test build**, and select the run for that push.
3. If the run succeeds, download the `supremacy-2018-win32-test` artifact. Share the run log if it fails.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:b3bfe51fe72d51d6191cd608726aa694ad3dbf53da7a0e26428b17c0de729158 -->

The `players` tab groups ESP choices in one multiselect. Choose a feature and team under `ESP color` to edit its color; weapon text and icons can be enabled together. Existing configurations are imported, including the original health gradient. The visual settings selector groups enemy, friendly, self chams and glow; enemy chams support shaded and flat materials. The `visual extras` tab includes weapon chams, flat self chams and a proximity-based grenade warning.

The `twist` tab provides optional experimental moving twist and a hold key for forced real-yaw oscillation, with amount and period controls. Anti-aim and a yaw mode must be enabled for the key to work. Stand and air fake body menus include jitter and custom offsets, configured in the `twist` tab. The provided files contain distortion configuration names but no complete distortion implementation, so the key uses a bounded oscillation rather than claiming to reproduce that source.

The patch also fixes standing resolver feedback, prediction input guards and the original hitchance calculation, which counted 256 spread seeds against a 255-seed threshold. This remains a test build: game behavior and the experimental anti-aim have not been validated in game, the requested twist resolver is not implemented, and no performance comparison with the original has been established.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->


<!-- /coderabbit-ai-generated:v1 -->
