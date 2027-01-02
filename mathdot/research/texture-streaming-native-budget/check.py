"""Calculated native-streaming bounds. No engine, GPU, I/O benchmark, or screenshots."""
import json, math
MiB=1024**2
GiB=1024**3
N=384  # 128 materials x 3 separate 4096² BC7/BC5-class maps.
B=2048*MiB
def chain(mip):
    """Square, 16-byte BC5/BC7 block, full resident suffix, including 1x1."""
    return sum(max(1,(4096>>m)+3>>2)**2*16 for m in range(mip,13))
m=[chain(i) for i in range(13)]
# independent formula and exact basic sanity checks.
assert m[0]==sum(((max(1,4096>>j)+3)//4)**2*16 for j in range(13))
assert m[0]>m[1]>m[2]>m[3]
floor=N*m[3]
whole=N*m[0]
def resident(full, mid=0):
    assert full+mid<=N
    return floor+full*(m[0]-m[3])+mid*(m[1]-m[3])
def max_fine(cap,target):
    return max(0,min(N,(cap-floor)//(m[target]-m[3])))
# Source's target tolerance, not a guarantee that allocations or current mip match.
high=B+B//20
low=B-B//20
hyst=[]
for full in range(N+1):
    for mid in range(N-full+1):
        mem=resident(full,mid)
        if B<mem<=high:
            hyst.append((mem,full,mid))
mem,full,mid=max(hyst)
cases=[]
# Perfectly cold independent visible material groups. Baseline 200 op/s is a
# nominal steady-rate serialization bound; no credit for any stalls or evictions.
# Allow one initial immediate operation, then equally spaced nominal starts.
for count in (8,12,24,30,32,40):
    for target in (0,1,2):
        tex=count*3
        steps=tex*(3-target)
        io_bytes=tex*sum(m[j] for j in range(target,3))
        cases.append({"materials":count,"textures":tex,"target_mip":target,
            "requested_resident_bytes":floor+tex*(m[target]-m[3]),
            "fits_2GiB_payload":floor+tex*(m[target]-m[3])<=B,
            "normal_reload_operations":steps,
            "nominal_steady_rate_seconds":steps/200,
            "nominal_first_to_last_op_start_seconds":max(0,steps-1)/200,
            "operations_in_0_5s_steady":100,
            "at_least_unfinished_ops_after_0_5s_steady":max(0,steps-100),
            "required_steady_rate_to_start_all_0_5s_ops_per_sec":2*steps,
            "approx_suffix_payload_read_bytes_if_no_cache":io_bytes,
            "flush_direct_ops":tex,
            "flush_direct_suffix_payload_read_bytes_if_no_cache":tex*m[target]})
# Memory reservations: source +5% hysteresis and one illustrative concurrent
# new full-res replacement; old payload already counted in current memory.
# Real render driver deferral/staging allocations and other VRAM must be measured.
headroom=[]
for outside_mib in (0,256,384,512,768):
    for extra_replacements in (0,1,4,8):
        reserve=outside_mib*MiB+extra_replacements*m[0]
        ceiling=max(0,math.floor((B-reserve)/1.05/MiB))
        headroom.append({"nonstreamed_reserve_mib":outside_mib,
            "illustrative_new_full_replacements":extra_replacements,
            "configuration_ceiling_mib_model":ceiling,
            "modeled_max_bytes_with_5pct":ceiling*MiB+(ceiling*MiB)//20+reserve})
print(json.dumps({"scope":"calculated BC block payload and nominal operation schedule; not measured GPU hard cap or exact thread timings",
    "source_blob_streaming_cpp":"3c26b8b79dec3f91b3a54622b7acc263ba56bace",
    "source_blob_streaming_h":"53a8ce031d676ce4d179fa519e51f663d90d64ec",
    "native_source_reload_rate_default":200,
    "full_asset_texture_count":N,"per_texture_mip_suffix_bytes":m,
    "full_bytes":whole,"floor_mip3_bytes":floor,"budget_bytes":B,"source_hysteresis_high_bytes":high,"source_hysteresis_low_bytes":low,
    "target_above_budget_within_hysteresis":{"bytes":mem,"full_textures":full,"mip1_textures":mid,"mip3_textures":N-full-mid},
    "max_textures_at_target_with_rest_at_mip3":{str(target):{"strict_payload_budget":max_fine(B,target),"hysteresis_low":max_fine(low,target)} for target in (0,1,2)},
    "cold_material_transition_cases":cases,"illustrative_headroom":headroom},indent=2))
