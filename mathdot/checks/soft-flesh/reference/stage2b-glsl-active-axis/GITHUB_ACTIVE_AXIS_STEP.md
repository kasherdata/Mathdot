# Proposed replacement diagnostic step in existing dots-soft-glsl-diagnostic.yml
Source-only handoff, no workflow edits or new triggers. Existing inactive Vulkan run underway; wait for pass/failure and any needed correction before changing the existing workflow. Current workflow installs lavapipe/Xvfb, pins unchanged conforming source blobs, caches build, and builds one linked Mathdot candidate. It triggers only on its own YAML path. Use a single deliberate workflow commit after parent approval to replace the inactive step with active-axis, retaining the existing build and source pins, permissions: contents:read, concurrency/cancel-in-progress:false, persist-credentials:false, and artifact if:always. Rename display title/job/artifact to active-axis to avoid mislabeling. Do not increase automatic branch triggers.

Archived active reference at exact 0b88a8904d1417d22662aeebd0196d7347c65354; all five Git blob IDs checked against local source. It is a standalone one-cell diagnostic of algorithmic A-metric contact QP, not actual native soft-body input or physical impulse validation. QA native actual-input slice is still uncompiled/unrun; do not include it in this exact unchanged candidate build until independently ready. That slice modifies test-only engine source/build and would require updated source pins, explicit native compile/capture and separate result semantics. In particular a standalone shader PASS cannot substitute for actual native PREPARE/CELLS force capture.

Replace only the existing "Actual standalone generated-cube inactive Vulkan diagnostic" step following "Build exact unchanged linked Mathdot" and preceding upload-artifact. Example source (parent reviews before committing):

      - name: Actual standalone generated-cube active-axis Vulkan diagnostic
        id: stage2b_active_glsl
        timeout-minutes: 6
        run: |
          set -euo pipefail
          REF=mathdot/checks/soft-flesh/reference/stage2b-glsl-active-axis
          ART="$PWD/artifacts/stage2b-glsl-active"
          mkdir -p "$ART"
          test ! -e "$ART/actual-result.json"
          test ! -e "$ART/raw-audit.json"
          test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
          test -x "$SOFT_ENGINE"
          sha256sum -c artifacts/candidate-binary.sha256 | tee "$ART/candidate-binary-check.log"
          sha256sum "$SOFT_ENGINE" > "$ART/executed-binary.sha256"
          test "$(cut -d' ' -f1 "$ART/executed-binary.sha256")" = "$(cut -d' ' -f1 artifacts/candidate-binary.sha256)"
          # Archive/source pins are deliberately independent of workflow commit.
          test "$(git hash-object "$REF/component_active_axis.comp.glsl")" = a5af7ec11656cef647b2930ba0b57c2c0dec0956
          test "$(git hash-object "$REF/fixtures.json")" = 87d1f31e2af4aa8580bf081f300a62139026a66e
          test "$(git hash-object "$REF/runner/project.godot")" = 376357a6c10d69a711ec79d0e7512398de23eb29
          test "$(git hash-object "$REF/runner/run_fixture.gd")" = 7ed3304928ff82174286ae2091f8a090f2de8061
          test "$(git hash-object "$REF/runner/audit_actual_raw.py")" = bf6fb8d69c9b196481ae6e18670dad4db80daee3
          {
            printf '%s  %s\n' b2d58245ecfb4badce14be105af0ee73b45c4950219dd61585810674313c9bf6 "$REF/component_active_axis.comp.glsl"
            printf '%s  %s\n' 22b83fccc5bee9ba0ae632e55af96e87923e35860479759c108a1be82b7a4acb "$REF/fixtures.json"
            printf '%s  %s\n' c8b10412d7c37c558be05841a44f74d00b1704a8a957d76564231d559cb168e8 "$REF/runner/project.godot"
            printf '%s  %s\n' b70675468681b7d63d7cdf718a4cc62698f775ac77df3bf7b6b28062a6e797a1 "$REF/runner/run_fixture.gd"
            printf '%s  %s\n' 578489835aa064e2ce76ea65c06e154753b4abf302f666ff6c9809295f58f257 "$REF/runner/audit_actual_raw.py"
          } > "$ART/source-pins.sha256"
          sha256sum -c "$ART/source-pins.sha256"
          # Keep checkout read-only; temporary Godot import/cache and auditor copy.
          stage="$(mktemp -d "$RUNNER_TEMP/stage2b-active.XXXXXX")"
          mkdir -p "$stage/runner" "$stage/cache" "$stage/config" "$stage/data"
          cp "$REF/component_active_axis.comp.glsl" "$REF/fixtures.json" "$stage/"
          cp "$REF/runner/project.godot" "$REF/runner/run_fixture.gd" "$REF/runner/audit_actual_raw.py" "$stage/runner/"
          for f in component_active_axis.comp.glsl fixtures.json runner/project.godot runner/run_fixture.gd runner/audit_actual_raw.py; do
            cmp "$REF/$f" "$stage/$f"
          done

          candidates=()
          for f in /usr/share/vulkan/icd.d/lvp_icd.x86_64.json /usr/share/vulkan/icd.d/lvp_icd.json; do
            if [ -r "$f" ]; then candidates+=("$f"); fi
          done
          test "${#candidates[@]}" -ge 1
          icd="${candidates[0]}"
          python - "$icd" <<'PY'
          import json,pathlib,sys
          d=json.loads(pathlib.Path(sys.argv[1]).read_text())
          assert 'libvulkan_lvp.so' in d['ICD']['library_path'],d
          PY
          cp "$icd" "$ART/software-icd.json"
          export VK_DRIVER_FILES="$icd" VK_ICD_FILENAMES="$icd" LIBGL_ALWAYS_SOFTWARE=1
          unset VK_ADD_DRIVER_FILES
          export XDG_CACHE_HOME="$stage/cache" XDG_CONFIG_HOME="$stage/config" XDG_DATA_HOME="$stage/data"
          timeout --signal=TERM --kill-after=10s 30s xvfb-run -a -s '-screen 0 640x480x24 -nolisten tcp' vulkaninfo --summary > "$ART/vulkan-selected-summary.txt" 2>&1
          # Exactly the linked Mathdot candidate; no headless/schema fallback.
          /usr/bin/time -v -o "$ART/diagnostic-walltime.txt" \
            timeout --signal=TERM --kill-after=15s 300s xvfb-run -a -s '-screen 0 640x480x24 -nolisten tcp' \
            "$SOFT_ENGINE" --path "$stage/runner" --display-driver x11 --rendering-driver vulkan \
            --rendering-method forward_plus --audio-driver Dummy --script res://run_fixture.gd \
            -- --out="$ART/actual-result.json" 2>&1 | tee "$ART/actual-run.log"
          ! grep -Eq 'SCRIPT ERROR|^ERROR:' "$ART/actual-run.log"
          test -s "$ART/actual-result.json"
          PYTHONDONTWRITEBYTECODE=1 python "$stage/runner/audit_actual_raw.py" "$ART/actual-result.json" \
            --fixtures "$stage/fixtures.json" --require-software | tee "$ART/raw-audit.json"
          python - "$ART/raw-audit.json" <<'PY'
          import json,pathlib,sys
          r=json.loads(pathlib.Path(sys.argv[1]).read_text())
          assert r['mode']=='actual_vulkan_independent_raw_audit' and r['passed'] is True
          assert r['dispatches']==51 and r['verified_accept']==34 and r['verified_refuse']==17
          assert r['verified_cpu_active_cases']==5 and r['exact_contact_coordinates']>0
          print('ACTUAL_STAGE2B_ACTIVE_AXIS_PASS dispatches=51 accepts=34 refusals=17')
          PY
          git diff --exit-code -- "$REF"

Upload existing artifacts/ using existing always-upload-artifact block. Rename artifact name inactive-vulkan to active-axis-vulkan (no other edits necessary). Do not add continue-on-error: this diagnostic is the next purposeful job and a failed active control must fail the job. If a subsequent independently ready real-input slice is deliberately included in the same invocation, preserve separate phases/status and codes. Only then consider continue-on-error paired with explicit final outcome gate to avoid one phase blocking the other. No source/CI change today.

## Why the auditor is required

The runner checks actual Vulkan provider/driver, source hash, actual Godot-compiled SPIR-V nonempty, 51 dispatches, 34 positive/17 negative status generation, all expected CPU tolerances, independent ordinary upper scalar interval update, actual represented axis displacement constraints/exact contact coordinates and velocity signs, and exact negative output sentinel bytes. The pinned auditor independently re-decodes raw status/output bytes and verifies actual result identity, software Vulkan, every physical axis/holder/plane/travel endpoint with Fraction, hard base zero normal, no inward velocity at reached bounds, independent upper scalar interval solution, CPU comparison, and all 17 byte-identical refusals. A schema-only output fails both actual result count and auditor mode gate. Do not claim active GPU pass if runner or audit fail, even if shader compilation succeeds.

## Budget and artifacts

No extra build within that job; existing build candidate used once. 51 local dispatch/submit/sync pairs, 102 readbacks, 204 storage buffers allocated sequentially/freed; total 51*400=20,400 bytes raw output/status (hex encoded in actual result). Shader compiles once. Worst bounded solver workload per accepted/inactive diagnostic up to four joint tangent box-QPs, each 81 enumerations of 4x4 factor/KKT (324 candidate sets); actual inactive cases short circuit, 5 reference active cases exercise few contacts. Software CPU device startup, shader/pipeline compile, and stalls dominate; 5-min run +30s backend probe within 6-minute step timebox. Timing is wall time of full software diagnostic only, not engine/render/game performance. Artifacts/ stage2b-glsl-active adds raw actual result (~60–100KB), raw-audit JSON, source pins/checks, ICD manifest & summary, command log and walltime, plus existing candidate binary hash. No images, user assets, binary/checkout/cache uploads. If runner fails, raw actual result/log may still be useful, retained by existing if:always. An absent raw audit is a failed diagnostic, not partially verified success.
