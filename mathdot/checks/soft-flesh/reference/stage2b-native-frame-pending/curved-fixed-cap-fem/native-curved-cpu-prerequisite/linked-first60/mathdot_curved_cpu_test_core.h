#ifndef MATHDOT_CURVED_CPU_TEST_CORE_H
#define MATHDOT_CURVED_CPU_TEST_CORE_H
#ifdef MATHDOT_CURVED_CPU_CAPTURE_TEST
// Test-only opaque C++ boundary. No exception may cross any of these calls.
#include <cstddef>
#include <cstdint>
struct MathdotCurvedCPUStats {
    double residual_N, upper_force_N, lower_force_N, complementarity_J, min_J, volume_ratio, linear_residual_N;
    uint32_t touch, loaded, newton, pcg, blocked, backtracks;
};
extern "C" {
void *mathdot_curved_cpu_create(const double *rest, const uint32_t *cells, const uint32_t *cap, char *reason, std::size_t reason_size) noexcept;
bool mathdot_curved_cpu_prepare(void *opaque, double plane, double *q, double *v, MathdotCurvedCPUStats *stats, char *reason, std::size_t reason_size) noexcept;
bool mathdot_curved_cpu_read(void *opaque, double *q, double *v) noexcept;
bool mathdot_curved_cpu_commit(void *opaque) noexcept;
void mathdot_curved_cpu_discard(void *opaque) noexcept;
void mathdot_curved_cpu_destroy(void *opaque) noexcept;
}
#endif // MATHDOT_CURVED_CPU_CAPTURE_TEST
#endif
