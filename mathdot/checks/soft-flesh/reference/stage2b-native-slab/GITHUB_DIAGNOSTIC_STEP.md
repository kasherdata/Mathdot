# Proposed next actual inactive GLSL native diagnostic workflow step
Source-only handoff. No workflow/CI/repository modification or invocation. Current branch workflow inspected: .github/workflows/dots-soft-body.yml on review/dots-build-soft-body. Wait for existing conforming native run result. This is a future **standalone actual Vulkan diagnostic using the current linked Mathdot candidate**, not a real engine point pipeline test or a new build. All 43 fixture dispatches must actually execute, not schema-only.

## Insertion and failure handling
The workflow's install step already installs xvfb, xauth, mesa-vulkan-drivers, vulkan-tools and Python environment. Build sets SOFT_ENGINE to absolute candidate binary and writes artifacts/candidate-binary.sha256. Put the step below after existing candidate geometry/native tests (or after candidate origin controls) and before "Rebuild pinned legacy solver..." restores cpp/glsl/header and recompiles same binary. Do not use the legacy rebuilt binary. No modification to the read-only contents permissions, existing source/legacy hash pins, old native parity checks or artifact retention.

If preserving the old legacy parity run even when new diagnostic fails, set continue-on-error only on this step and add a final outcome gate **after** existing corrected zero-mode comparison. The final gate is mandatory, because otherwise continue-on-error could falsely make a failed GPU check green. Existing upload-artifact if:always captures diagnostic JSON/log on both success and failure. If earlier candidate build/tests fail and this step is skipped, mark diagnostic unrun, not passed. Do not reuse schema receipts as actual result.

Suggested step (review/pin before parent makes any edit):

    - name: Actual standalone generated-cube inactive Vulkan diagnostic
      id: stage2b_glsl
      continue-on-error: true
      timeout-minutes: 6
      run: |
        set -euo pipefail
        REF=mathdot/checks/soft-flesh/reference/stage2b-glsl-inactive
        ART="$PWD/artifacts/stage2b-glsl"
        mkdir -p "$ART"
        test ! -e "$ART/actual-result.json"
        test "$(git rev-parse HEAD)" = "$GITHUB_SHA"
        test -x "$SOFT_ENGINE"
        sha256sum -c artifacts/candidate-binary.sha256 | tee "$ART/candidate-binary-check.log"
        sha256sum "$SOFT_ENGINE" > "$ART/executed-binary.sha256"
        test "$(cut -d' ' -f1 "$ART/executed-binary.sha256")" = "$(cut -d' ' -f1 artifacts/candidate-binary.sha256)"
        {
          printf '%s  %s\n' c77e674ad750e9f3c333b9738f6ff825bcceeb54d5ebd16d22f6c908d0069616 "$REF/component_inactive.comp.glsl"
          printf '%s  %s\n' ca2b13471254c5b415ced0cebd7dbc1ce72cab00762fa2e56cc52f8ea06bd9fe "$REF/fixtures.json"
          printf '%s  %s\n' 743e90483e8b98e613e48eda1ecea3bcbb55272ed24cbd4e5eeb544abe392218 "$REF/runner/run_fixture.gd"
          printf '%s  %s\n' e137b818e324b93b2f2c4d0d664d2d5f58310921d274bdd53afd73be45c2b70e "$REF/runner/project.godot"
        } > "$ART/source-pins.sha256"
        sha256sum -c "$ART/source-pins.sha256"
        # Never let Godot cache/import writes touch the tracked checkout.
        stage="$(mktemp -d "$RUNNER_TEMP/stage2b-glsl.XXXXXX")"
        mkdir -p "$stage/runner" "$stage/cache" "$stage/config" "$stage/data"
        cp "$REF/component_inactive.comp.glsl" "$REF/fixtures.json" "$stage/"
        cp "$REF/runner/run_fixture.gd" "$REF/runner/project.godot" "$stage/runner/"
        cmp "$REF/component_inactive.comp.glsl" "$stage/component_inactive.comp.glsl"
        cmp "$REF/fixtures.json" "$stage/fixtures.json"
        cmp "$REF/runner/run_fixture.gd" "$stage/runner/run_fixture.gd"
        cmp "$REF/runner/project.godot" "$stage/runner/project.godot"

        candidates=()
        for f in /usr/share/vulkan/icd.d/lvp_icd.x86_64.json /usr/share/vulkan/icd.d/lvp_icd.json; do
          if [ -r "$f" ]; then candidates+=("$f"); fi
        done
        test "${#candidates[@]}" = 1
        icd="${candidates[0]}"
        python - "$icd" <<'PY'
        import json, pathlib, sys
        d=json.loads(pathlib.Path(sys.argv[1]).read_text())
        assert 'libvulkan_lvp.so' in d['ICD']['library_path'], d
        PY
        cp "$icd" "$ART/software-icd.json"
        export VK_DRIVER_FILES="$icd" VK_ICD_FILENAMES="$icd" LIBGL_ALWAYS_SOFTWARE=1
        unset VK_ADD_DRIVER_FILES
        export XDG_CACHE_HOME="$stage/cache" XDG_CONFIG_HOME="$stage/config" XDG_DATA_HOME="$stage/data"
        timeout --signal=TERM --kill-after=10s 30s xvfb-run -a -s '-screen 0 640x480x24 -nolisten tcp' vulkaninfo --summary > "$ART/vulkan-selected-summary.txt" 2>&1
        # The actual runner supplies all 43 fixture records; NEVER --headless or --schema-only.
        timeout --signal=TERM --kill-after=15s 300s xvfb-run -a -s '-screen 0 640x480x24 -nolisten tcp'           "$SOFT_ENGINE" --path "$stage/runner" --display-driver x11 --rendering-driver vulkan           --rendering-method forward_plus --audio-driver Dummy --script res://run_fixture.gd           -- --out="$ART/actual-result.json" 2>&1 | tee "$ART/actual-run.log"
        ! grep -Eq 'SCRIPT ERROR|^ERROR:' "$ART/actual-run.log"
        test -s "$ART/actual-result.json"
        python - "$ART/actual-result.json" "$stage/fixtures.json" <<'PY'
        import json, math, pathlib, re, struct, sys
        r, manifest=(json.loads(pathlib.Path(p).read_text()) for p in sys.argv[1:])
        assert r['mode']=='actual_vulkan' and r['passed'] is True and r['errors']==[], r
        assert r['dispatches']==43 and r['verified_accept']==28 and r['verified_refuse']==15
        assert r['schema_accept']==28 and r['schema_refuse']==15
        assert r['driver']=='vulkan' and r['renderer']=='forward_plus' and r['display'].lower()=='x11'
        assert re.search(r'\b(llvmpipe|lavapipe)\b',r['device_name'],re.I),r['device_name']
        assert r['fixture_sha256']=='ca2b13471254c5b415ced0cebd7dbc1ce72cab00762fa2e56cc52f8ea06bd9fe'
        assert r['shader_sha256']=='c77e674ad750e9f3c333b9738f6ff825bcceeb54d5ebd16d22f6c908d0069616'
        assert r['godot_spirv_bytes']>0 and re.fullmatch(r'[0-9a-f]{64}',r['godot_spirv_sha256'])
        cases=r['cases']
        assert len(cases)==len(manifest['fixtures'])==43
        for actual,expected in zip(cases,manifest['fixtures']):
            assert actual['label']==expected['label'] and actual['generation']==expected['generation']
            assert actual['dispatched'] is True and actual['passed'] is True
            status=bytes.fromhex(actual['actual_status_hex'])
            output=bytes.fromhex(actual['actual_output_hex'])
            assert len(status)==16 and len(output)==384
            code,node,stage,gen=struct.unpack('<4I',status)
            assert list((code,node,stage,gen))==actual['actual_status']
            assert code==expected['expected_status'] and gen==expected['generation']
            if code:
                assert actual['output_byte_identical'] is True and output==bytes.fromhex(expected['initial_output_hex'])
            else:
                assert node==0xffffffff and stage==4
                data=struct.unpack('<96f',output)
                assert all(math.isfinite(v) for v in data)
                # Secondary independent raw-byte comparison, not only runner summaries.
                for i,ref in enumerate(expected['cpu_expected']):
                    x,v,reaction=data[12*i:12*i+4],data[12*i+4:12*i+8],data[12*i+8:12*i+12]
                    assert x[3]==v[3]==reaction[0]==reaction[1]==reaction[3]==0
                    assert max(abs(a-b) for a,b in zip(x[:3],ref['x']))<=2e-6
                    assert max(abs(a-b) for a,b in zip(v[:3],ref['v']))<=2e-4
                    assert abs(reaction[2]-ref['reaction_z'])<=5e-7
                    if i in (0,2,4,6): assert x[2]==v[2]==0
                    else: assert reaction[2]==0
                assert actual['max_upper_ordinary_position_error_m']<=2e-6
                assert actual['max_upper_ordinary_velocity_error_m_s']<=2e-4
        print('ACTUAL_STAGE2B_GLSL_PASS dispatches=43 accepts=28 refusals=15')
        PY
        git diff --exit-code -- "$REF"

Final outcome gate (before always-upload-artifact; after existing legacy/zero-mode checks):

    - name: Require actual standalone Vulkan diagnostic outcome
      if: always()
      run: |
        set -euo pipefail
        test "${{ steps.stage2b_glsl.outcome }}" = success

If parent chooses not to allow normal parity tests to continue on diagnostic failure, omit continue-on-error and the final outcome gate, and preserve the ordinary job failure status instead. Do NOT mark only schema/compile success as this actual dispatch step. The current workflow on.push.paths excludes this reference folder and workflow YAML itself; a new purposeful run requires parent to explicitly authorize/trigger a matching change or a reviewed dispatch mechanism. No assumption that a reference-only commit triggers it.

## Budget and artifact scope

No extra engine build. Exactly 43 local compute dispatches, 43 submit/sync pairs, 86 synchronous buffer readbacks and 172 small storage allocations (4 distinct buffers/case), sequential free. Per case 144B parameter +640B input +384B output +16B status (~1.2 KiB), all 43 readbacks 43*400=17,200 bytes excluding overhead. One shader compile/pipeline, one tiny one-invocation compute step per fixture; 28 valid diagnostic solves use at most a few hundred arithmetic ops each; 15 refusals mostly branch out. No reliable wall-clock or GPU timing estimate without supported hardware. Software Vulkan startup/device/pipeline and sync/readback will dominate; plausible seconds-to-tens, 300 s run timebox plus 30 s backend probe within 6 min step. This is not a game or realtime benchmark. Keep timeout failures and actual result incomplete as failed.

Existing artifact upload includes artifacts/stage2b-glsl only additional folder (raw output/status JSON roughly 50–100 KiB, short command log, Vulkan summary, source pins, software ICD manifest and executed binary checksum). No screenshot or user asset; no binary or project cache upload. Existing legacy trace and old artifacts untouched. Run on already-installed lavapipe only, do not use user's PC. The standalone fixture does not exercise actual Mathdot prepare or cell forces, original pad/holder scene, active GLSL solver, GPU appearance, or gameplay speed. A PASS is limited to compiled inactive shader arithmetic and declared refusal behavior on actual Vulkan software/native binary.
