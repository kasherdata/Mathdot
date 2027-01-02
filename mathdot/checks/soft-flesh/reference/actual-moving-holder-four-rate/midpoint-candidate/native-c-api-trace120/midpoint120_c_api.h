#ifndef MD_TEST_MIDPOINT120_C_API_H
#define MD_TEST_MIDPOINT120_C_API_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#define MDMP120_NOEXCEPT noexcept
#else
#define MDMP120_NOEXCEPT
#endif
/* Isolated sequential diagnostic ABI v1. Single-threaded owner; pointers valid for their
 * declared lengths, disjoint output ranges, no use after destroy. Caller
 * verifies out-of-band SHA256 of pinned fixture and packet before create.
 * Input copied; no host allocations used by wrapper. 120 committed steps max.
 * A successful prepare never changes committed state. Valid commit is an
 * allocation-free noexcept swap; matching expected step and prepared revision required. */
enum { MDMP120_ABI_VERSION = 1, MDMP120_DOF = 1215, MDMP120_INPUT_COUNT = 3645, MDMP120_BOUNDS_COUNT = 652, MDMP120_ERROR_MAX = 256, MDMP120_MAX_STEPS = 120 };
typedef struct mdmp120_handle mdmp120_handle;
typedef struct mdmp120_geometry {
    double volume_ratio, min_J, max_skin, max_dome, max_principal, max_all, min_z_m, max_slide_m;
} mdmp120_geometry;
typedef struct mdmp120_stats {
    uint32_t abi_version, iterations, evaluations, backtracks, swaps;
    double residual_N, max_linear_residual_N;
    mdmp120_geometry endpoint, midpoint;
} mdmp120_stats;
typedef enum mdmp120_status { MDMP120_OK=0, MDMP120_INVALID=1, MDMP120_REFUSED=2, MDMP120_STATE=3 } mdmp120_status;
uint32_t mdmp120_abi_version(void) MDMP120_NOEXCEPT;
mdmp120_status mdmp120_create(const double *input, size_t input_count,
    const double *bounds, size_t bounds_count, mdmp120_handle **out,
    char *error, size_t error_capacity) MDMP120_NOEXCEPT;
mdmp120_status mdmp120_prepare(mdmp120_handle *h, uint32_t expected_step, double step_seconds, char *error, size_t error_capacity) MDMP120_NOEXCEPT;
mdmp120_status mdmp120_read_committed(const mdmp120_handle *h, double *q, size_t q_count,
    double *v, size_t v_count, uint32_t *revision) MDMP120_NOEXCEPT;
mdmp120_status mdmp120_read_prepared(const mdmp120_handle *h, double *q, size_t q_count,
    double *v, size_t v_count, double *midpoint, size_t midpoint_count,
    mdmp120_stats *stats) MDMP120_NOEXCEPT;
mdmp120_status mdmp120_commit(mdmp120_handle *h, uint32_t expected_step) MDMP120_NOEXCEPT;
mdmp120_status mdmp120_discard(mdmp120_handle *h) MDMP120_NOEXCEPT;
void mdmp120_destroy(mdmp120_handle *h) MDMP120_NOEXCEPT;
#ifdef __cplusplus
}
#endif
#undef MDMP120_NOEXCEPT
#endif
