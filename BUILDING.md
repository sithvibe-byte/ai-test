<!-- coderabbit-ai-generated:v1 -->

# Windows baseline build

This workflow builds the Supremacy source supplied for this task at revision `05f689fee7aa08d7416b4cc7e3f838aa0869536d`. It applies the compatibility patch in this repository and builds the Release x86 configuration with Visual Studio 2022. The source is fetched from [the supplied repository](https://github.com/simv0lofficial/supremacy-12.04.2018).

1. Commit and push the changes on the task branch `coderabbit/csgo-practice-visuals/cf4aed1e`.
2. Open the repository’s **Actions** tab and select **Windows x86 baseline build**.
3. Open the run for that push. If it succeeds, download the `supremacy-2018-baseline-win32` artifact. If it fails, share the build log.

This is a baseline build for verifying the Windows toolchain. It does not contain the requested new resolver, anti-aim, lag-compensation, or visual features, and it has not been tested in the game.
