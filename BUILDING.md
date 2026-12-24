<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:0669695ba95a153f1f683fed6804939a873ec45acbe85275e8a36c268e62a13d -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:861f553bc069a9610a54f43183ab2fb6793a40e34a9b872de18ed394254a1c1d -->

# Windows test build

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:69451e7b8cdc4702e24e8978cf658a19249a103c72108903edd2eb0ff814d58a -->

The workflow builds the supplied [Supremacy source](https://github.com/simv0lofficial/supremacy-12.04.2018) at revision `05f689fee7aa08d7416b4cc7e3f838aa0869536d`, applying this repository’s patches. It runs helper tests and compiles Release x86 using Visual Studio 2022. Hook registration requires the 32-bit MSVC-compatible member-function pointer layout; the build rejects incompatible layouts. Avoid using MinGW cross-builds for game testing.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:ebd28250edefaab60bf882b9fee9972d8d2e7dbfef84e85279828e93ed8f5ce4 -->

1. Commit and push the changes on task branch `coderabbit/aimbot-body-target-preference/a0e2c3eb` to start the build.

<!-- /coderabbit-ai-generated:v1 -->
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:78cdccd9c26d6dc7eb7789c1996a4079ff325d02f776b67f869e25e8f14700f7 -->

2. Open **Actions → All workflows** and select the **Windows x86 test build** run for that push.

<!-- /coderabbit-ai-generated:v1 -->
<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:adfb22636ac2830493e0c046864740824d9f7250d6c0648268dc5bb370eb3985 -->

3. If the run succeeds, download the `supremacy-2018-win32-test` artifact. Share the run log if it fails.

Press **Insert** to open the menu. Choose a section on the left and a tab across the top; use the arrows at the bottom to navigate pages. Long dropdown lists have their own previous and next controls. Click a color swatch, then choose a color. Existing configuration keys remain the same.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:b3bfe51fe72d51d6191cd608726aa694ad3dbf53da7a0e26428b17c0de729158 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a331a4bb75bc9905a12b62cd4cb95e3e7d34bbe91bcebb2fdde80c7cf5bc6ae9 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9c6829240a8147eaf368426b2be82538d036a5edc752efee48d589244dac03c4 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:900d49c5b8e2ccf2048b1a9f1eb1bf2e8fa9122710a40896e4ab514c6480cfea -->

The `players` tab groups ESP choices in one multiselect. Choose a feature and team under `ESP color` to edit its color; weapon text and icons can be enabled together. Existing configurations are imported, including the original health gradient. The visual settings selector groups enemy, friendly, self chams and glow. Player and weapon chams offer shaded, flat, glow, crystal and two wireframe materials. Self chams default to `legacy`, which preserves the previous flat-self setting. The `visual extras` tab also includes a proximity-based grenade warning. Player boxes use the supplied fork’s projected collision bounds and outline style; historical skeletons and projectile glow have separate controls. World material settings retain night-mode prop coloring when transparency is disabled. The misc tab includes a 3D hitmarker, matched to local bullet impacts and hurt events in either order. <!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:96ffee57afc5de7ccb0b12754d2741e902e34dc7b45caed45c05213ed960d6db -->

Glow chams use the existing visible, invisible, self, and weapon color pickers. The `visual extras` tab defaults weapon chams to `overlay`, drawing the skinned weapon first; `weapon overlay opacity` controls the second pass. Choose `replace` for the earlier single-pass behavior and use `weapon opacity` for that mode. Other active engine material overrides continue to take priority. The new materials and skin layering require in-game visual testing.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:f3c413453f8caacc7c3d0cc1a085dad0d1bd31d307c71bbe5fc3c840d3bf6e89 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:facdca6a539d38c50ee06c9e983a78ea74253114af295f16dd1f1854a5a1db1e -->

The `twist` tab provides optional experimental moving twist and a hold key for forced real-yaw oscillation, with amount and period controls. Anti-aim and a yaw mode must be enabled for the key to work. Stand and air fake body menus include jitter and custom offsets, configured in the `twist` tab. The provided files contain distortion configuration names but no complete distortion implementation, so the key uses a bounded oscillation rather than claiming to reproduce that source. The default anti-aim uses the supplied fork’s directional cover sampling. Standing controls include avoid-last-move and flick-twice options; the existing manual and optional twist controls remain available.

<!-- /coderabbit-ai-generated:v1 -->

The separate `onetap aa` tab enables an adapted legacy breaker and distortion from the supplied reconstruction; the main anti-aim enable must also be on. Its mode uses the existing movement, packet and animation interfaces and supersedes the original yaw and fake-last-move controls while active. The source's other fake-angle branch and optional pseudo-weapon safe-break check are unavailable. <!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:f09f4b645e9e3b8b27fa1cfb88f40ffef4977c645852d334797e5a83eb6ef46d -->

OneTap no longer alternates packet sends on its own when fake lag is off. The engine keeps its original movement command limit. These changes address possible causes of local rubberbanding; confirm the result in-game.

<!-- /coderabbit-ai-generated:v1 --> Test all behavior in the target client.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:89df505a554efa6a0abe43546138a2eed6cc161a263a0dcdd9f18ca07dc37a81 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:7fbdb94d68020100633f9be2416728b4de8d12f0222809acb0e02acf8e593db4 -->

Fake latency uses recorded incoming sequences without crossing a reliable-state change; it may add less latency when suitable history is unavailable. The fake-latency slider specifies extra delay in milliseconds. The server’s maximum unlag still limits usable history. While fake latency is active, the engine schedules events normally instead of forcing all pending events immediately. Enemy history chams draw a valid recorded pose and work independently of normal enemy chams.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:46508896113d9052749eb19d83a0355061de40506fe2fbc5a8f22db913df9b28 -->

Hold the `automatic peek` key to record a position; after a shot, movement returns toward that position while the key remains held. A circle marks the position. Return movement does not navigate around obstacles. The `directional auto-strafe` option uses movement input and requires automatic strafe to be enabled.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4b209151e115ecee4d1f0ef2cf054c8d3e249edb78799464aa0d7fe2cb6a8fe1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:15540dcb084ef30d17a1e2575e2746d44113a4ea601b77cbbb02b71bb95f1d34 -->

The `twist` tab has manual direction toggles with on-screen arrows. Choose custom binds or movement keys; tapping a direction toggles it and double-tapping selects the direction used by the experimental fake last-move option. When idle on the ground, it issues a small, spaced movement pulse toward the chosen angle on a real-yaw command and yields to scheduled LBY updates. Enable a standing fake-body mode for its LBY behavior. These controls require anti-aim with a yaw mode enabled. The `visual extras` tab has local LBY and predicted twist ghosts; twist prediction requires moving twist to be enabled. Fake last-move timing and effect need in-game testing.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:17b4d17d1e6611bcc61283d19448d6497cbcc882981bdc4bd671d501b5af5312 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:762926a4e29c26a966b2497d07deaa17b8c003ddb9aabc32221155dbafd68f24 -->

The experimental standing twist has selectable side and strength. Enable anti-aim, a standing yaw mode and fake yaw; it leaves scheduled LBY updates and fake last-move pulses in control. Its effectiveness requires in-game testing.

The `skin browser` tab groups weapons, knives, and gloves. Select a category, model, page, and skin; selections update the existing skin changer settings. Enable the skin changer in `skins`. Choosing a knife or glove skin also selects its model. IDs 10057–10060 use the Hydra glove model in the supplied game data. Existing manual paint IDs, wear, seed, and StatTrak settings remain in `skins`.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:3909492806ff920e5297b3351294626f6a7865546cc9348f56d9f599fac31a93 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:49233395fd018ba8990c86c957e2a85f3b730d55c9a09404d3c892357b1ac055 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1f777cef2868d03f0e755f71c51f381971137fdb96f350e6719f846f8e7ceab9 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1b295a597d9f6c3447c9fdc282cd42c3e9a2aa0bb09a3551f21427ddf9ff2631 -->

The aimbot option `allow lethal below minimum` caps direct and penetration minimums at the target’s health when enabled. Percentage thresholds retain their existing 100 HP scaling cap. Body-only selection excludes head preferences, automatic head preference respects the selected hitboxes, and pelvis and upper-chest scanning includes their centers. Aimbot-selected shots compensate recoil to match hitchance even when the manual `compensate recoil` option is off; untargeted shots still follow that option.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:c6d5f591a85f9ade416aa534be4b9c43b1651d27634b4b42d0f6795027bedef3 -->

The aimbot tab includes a `body aim preference` slider. <!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:29479b3d98671ceeb58fe5f07a6b11525473bbc0373cb03a457fba04df4f3cf2 -->

At 0% it adds no percentage-based preference; higher values try selected chest or body hitboxes first on that percentage of targeted shots.

<!-- /coderabbit-ai-generated:v1 --> At 100% it tries them on every targeted shot. If no selected torso point meets the damage threshold, the usual scan still runs. Body-only settings retain priority, and actual results also depend on available hitboxes, target selection, and hitchance. The slider does not change resolver or correction settings. Verify the behavior in game. After a head-targeted shot has an impact without a matched hurt event, the next shot at that player tries selected chest or body hitboxes first. A late matched hurt cancels the pending fallback. This detection depends on shot events and does not establish why the shot missed.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:cceef8785d30db94c79e497ae3e9e099e31070355f6b79a1e9ab19ac147ccc36 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:3ed1f4de292ac39b18d9bc31fe8c8840649eecf74b411c0cea905fac7975a23d -->

The `gk cover` direction option samples nearby and distant cover against the opponent closest to the crosshair. The standing fake-body option `gk timed` records the final moving command angle and uses it near predicted updates. The `twist` tab offers experimental `gk moving jitter`; it requires fake yaw and a walking yaw mode, and moving twist takes priority when both are enabled. Its separate grounded feet-yaw tracker uses the supplied implementation’s body-yaw input. These adaptations need in-game testing; further components and engine-specific prediction must be verified for a complete port.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

Multipoint now includes an `arms` option. Enabled capsule multipoints include two side points perpendicular to the capsule axis and the view direction; the existing scale controls their distance from the center.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:de1fd461791b3065a3fd38e2b21c8b63057c98bea3aca94d334941ff4a9801a7 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:e2e0983b308af1b9241b48c6e31696f56d17e2b24a1a4d7829888b2c74271b2c -->

The `resolver` override key supports hold or toggle mode. It selects the eligible enemy closest to the crosshair, locks that target while active, and starts at its reported body yaw. Horizontal mouse movement rotates the selected world yaw, shown by an arrow on the target. New animation records use that yaw; the aimbot waits for a matching reconstructed record when the selected yaw changes. The old offset setting remains in saved configurations but is hidden and no longer used. Target priority evaluates all eligible players, and head-target hitchance counts head hits. Enemy animation reconstruction retains its saved records but restores the live player eye angles and poses afterward. These changes need in-game verification.

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:0e21243b3982eaffd4d9af499d6c57adc483cb092fd5f430f87b320db33daae4 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:8f21a9e205ffd42c5d2861d7b867cae1e4adf2e36c73ee0fc3070168f0f0e553 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:dfbd8ea3aa6a47cf0cb8c49cd1feb9b25b6fe6ec97251a44bb5b1b2f0cf5c68e -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:81c314a10ea97adc1d31a5be93c89fcc777e768400a0a511e44d7bdb3eafe9af -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1bc9bef1615590c87da393187ffb452312e7caa6f84ce6f06cc59b5589e30b45 -->

The resolver ranks per-player yaw hypotheses separately for standing, moving, fake-walking and airborne records. When `correct anti-aim` is enabled, it tracks reliable unchoked movement updates even when those records do not need angle correction. A recent last-moving yaw can be used near the recorded position, and newer unreliable movement invalidates it. Alternating yaw detection groups repeated phase updates and can add a midpoint candidate; confirmed head hits and plausible head misses provide phase-specific feedback. Manual overrides and short-lag firing angles retain priority; feedback is cleared across dormancy, respawn and player changes. These are heuristics and need in-game testing.

<!-- /coderabbit-ai-generated:v1 --> <!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:4cab5c637efe699b5b282b23694478d22b381a92adbcc8c1aae4fe555bc0b97a -->

The resolver also considers a guarded layer-based lean and movement-weight offset, adapted from the supplied desync snippet, as an additional yaw hypothesis for continuous grounded records already being corrected. Existing shot feedback can promote or penalize it. The supplied playback-rate comparison requires alternate simulated animation states that this client does not have; its velocity reconstruction is also not applied to the existing animation pipeline. These are heuristic estimates and have not been validated in-game.

<!-- /coderabbit-ai-generated:v1 --> Anti-aim respects manual directions and skips ladders and noclip. Grounded movement-start records with consecutive unchoked updates can add foot-yaw hypotheses from all eight movement start-cycle tags in the supported 2018 model format. If tags are missing or cycles match multiple directions, the existing resolver provides the fallback; ambiguous matches remain separate candidates. This calculation is disabled when its model lookup or input checks fail.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:d590a5712d93e52ce2487495bebdf9bcaa39c79145af3e705a2ed4afc745a222 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:50a4d37e9fda34775f0dc00eeb4333639f0e6def7522923013e2481d0cb56ad2 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:9a9ff7035d40b4783598416498510dbc9ebb4e821150c00dd4d6584c84d08296 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:328a4461f4d69f2dd2e1d4ca4ae5f71fb6c9939eb9ba4c787de52f253b248fd4 -->

Remote players use normal client interpolation and live bone processing. Historical animation reconstruction and bone builds preserve the live render cache or invalidate it for rebuilding if the cache changes. Hit tests prepare the engine bone cache before installing a historical record and restore the saved cache metadata afterward. Resolver animation reconstruction uses a separate per-player state and stops at dormancy boundaries; predicted records retain their own bones. Restart the game before testing if a previous build disabled interpolation. Live movement, rubber banding and resolver accuracy still require in-game verification.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

The experimental `family moving twist` option uses the supplied recovered walking-yaw calculation with this project’s estimated feet and local animation update delta. It requires anti-aim, fake yaw and a walking yaw mode. Its range and clamp controls are in the `twist` tab. When enabled it takes precedence over the other moving-twist options. The supplied anti-aim reconstruction has missing functions and is not a full port.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a1e40cebcdc0b5da49bfc297322270dfb65aadf85bbd86ecd7553454cca32c1e -->

The resolver recognizes a recent observed body-yaw update on continuous grounded records. Firing yaw and the manual override retain priority; behavior and accuracy require game testing.

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:1a3792a9753c6c52e45c98b957e482e3044646181f754f8e43af8a248f4f31ba -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:477ed86599dc0da8c65f15b82610b1621518ee875d72fca5d4ec435c4882542b -->

For broken lag compensation, prediction blends the last two turn rates when three recent movement records agree on turn direction. Predicted records are kept separate from saved network records, and predicted poses and bones use the same animation state before restoring the live state. A grounded landing does not imply another jump; observed upward airborne velocity is still predicted, so repeated jumps may be underestimated. Random fake lag chooses one choke target per sent burst and respects the configured and engine limits. Penetration accounts for heavy armor head damage, uses the same ray length for target and wall clipping, and stops when a wall exit is invalid. These changes require in-game testing.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:ae50fe3c5d54c1abc8c512098b9dd5d17d63af7597eef0d0f236cd158e291ed8 -->

The patch also fixes standing resolver feedback, prediction input guards and the original hitchance calculation, which counted 256 spread seeds against a 255-seed threshold. <!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:a3ca00bdcbf93c3885e8aaba2f5378199986a95b3235ec9ca5dd73ae1e537ddc -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:86490db400e60ef736b669eeae882c919d945389a3adf3b314879969dfa7c9b4 -->

<!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:405705f804332ce25eb419f59d75701b54237d69d7ca5996084e431c7a6ebaf5 -->

Spread sampling uses the game's seed range and considers every pellet in each shot, including patterned shotgun pellets when supported by the client. Hitchance counts a shot when at least one pellet hits the target; head targets require a head hit. Qualifying spread rays for both visible and covered targets must pass the damage simulation using the selected point's thresholds and penetration setting. Sampling can take longer and remains an estimate, not a damage guarantee. These changes need testing in the target game build.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 --> <!-- coderabbit-ai-generated:v1 -->

<!-- coderabbit-ai-generated-section:v1:0eec4b05e5eca52cad93a609e0007a875485eaae2d7bbeb0c4e713e9faadcd48 -->

This remains a test build: game behavior, the experimental anti-aim and twist resolution have not been validated in game, and no performance comparison with the original has been established.

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->

<!-- /coderabbit-ai-generated:v1 -->


<!-- /coderabbit-ai-generated:v1 -->
