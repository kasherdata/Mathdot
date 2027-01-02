#ifndef MD_TEST_MIDPOINT_C_API_H
#define MD_TEST_MIDPOINT_C_API_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#define MDMP_NOEXCEPT noexcept
#else
#define MDMP_NOEXCEPT
#endif
/* Isolated diagnostic ABI v1. Single-threaded owner; pointers valid for their
 * declared lengths, disjoint output ranges, no use after destroy. Caller
 * verifies out-of-band SHA256 of pinned fixture and packet before create.
 * Input copied; no host allocations used by wrapper. One committed step max.
 * A successful prepare never changes committed state. Valid commit is an
 * allocation-free noexcept swap; only absence of a prepared state is refused. */
enum { MDMP_ABI_VERSION = 1, MDMP_DOF = 1215, MDMP_INPUT_COUNT = 3645, MDMP_BOUNDS_COUNT = 652, MDMP_ERROR_MAX = 256 };
typedef struct mdmp_handle mdmp_handle;
typedef struct mdmp_geometry {
    double volume_ratio, min_J, max_skin, max_dome, max_principal, max_all, min_z_m, max_slide_m;
} mdmp_geometry;
typedef struct mdmp_stats {
    uint32_t abi_version, iterations, evaluations, backtracks, swaps;
    double residual_N, max_linear_residual_N;
    mdmp_geometry endpoint, midpoint;
} mdmp_stats;
typedef enum mdmp_status { MDMP_OK=0, MDMP_INVALID=1, MDMP_REFUSED=2, MDMP_STATE=3 } mdmp_status;
uint32_t mdmp_abi_version(void) MDMP_NOEXCEPT;
mdmp_status mdmp_create(const double *input, size_t input_count,
    const double *bounds, size_t bounds_count, mdmp_handle **out,
    char *error, size_t error_capacity) MDMP_NOEXCEPT;
mdmp_status mdmp_prepare(mdmp_handle *h, double step_seconds, char *error, size_t error_capacity) MDMP_NOEXCEPT;
mdmp_status mdmp_read_committed(const mdmp_handle *h, double *q, size_t q_count,
    double *v, size_t v_count, uint32_t *revision) MDMP_NOEXCEPT;
mdmp_status mdmp_read_prepared(const mdmp_handle *h, double *q, size_t q_count,
    double *v, size_t v_count, double *midpoint, size_t midpoint_count,
    mdmp_stats *stats) MDMP_NOEXCEPT;
mdmp_status mdmp_commit(mdmp_handle *h) MDMP_NOEXCEPT;
mdmp_status mdmp_discard(mdmp_handle *h) MDMP_NOEXCEPT;
void mdmp_destroy(mdmp_handle *h) MDMP_NOEXCEPT;
#ifdef __cplusplus
}
#endif
#undef MDMP_NOEXCEPT
#endif
