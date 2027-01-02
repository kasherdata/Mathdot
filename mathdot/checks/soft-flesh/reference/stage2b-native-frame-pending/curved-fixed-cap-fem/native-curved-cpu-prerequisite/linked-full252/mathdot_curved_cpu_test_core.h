#ifndef MATHDOT_CURVED_CPU_TEST_CORE_H
#define MATHDOT_CURVED_CPU_TEST_CORE_H
#ifdef MATHDOT_CURVED_CPU_CAPTURE_TEST
// Test-only opaque C++ boundary; no exception may cross these calls.
#include <cstddef>
#include <cstdint>
struct MathdotCurvedCPUStableEvent {
    uint32_t iteration,ties;
    double alpha,delta_m,direct_difference_J,stable_difference_J,reserve_J,directional_J,strict_rhs_J,condition_inf,inverse_residual_inf,energy_ulp_J,coordinate_limit_m;
};
struct MathdotCurvedCPUStats {
    double residual_N,upper_force_N,lower_force_N,complementarity_J,min_J,volume_ratio,linear_residual_N;
    uint32_t touch,loaded,newton,pcg,blocked,backtracks;
    uint32_t release_warm_start_retry,stable_line_search_retry,stable_cap_then_warm_retry,stable_event_count;
    MathdotCurvedCPUStableEvent stable_events[40];
};
struct MathdotCurvedCPUContactState {
    uint32_t valid,loaded;
    double plane_m,upper_force_N;
    uint8_t positive_upper_mask[1215];
};
extern "C" {
void *mathdot_curved_cpu_create(const double *rest,const uint32_t *cells,const uint32_t *cap,const uint32_t *boundary,char *reason,std::size_t reason_size) noexcept;
bool mathdot_curved_cpu_prepare(void *opaque,double plane,double *q,double *v,MathdotCurvedCPUStats *stats,char *reason,std::size_t reason_size) noexcept;
bool mathdot_curved_cpu_read(void *opaque,double *q,double *v) noexcept;
bool mathdot_curved_cpu_read_contact(void *opaque,MathdotCurvedCPUContactState *out) noexcept;
uint32_t mathdot_curved_cpu_extended_digits() noexcept;
bool mathdot_curved_cpu_commit(void *opaque) noexcept;
void mathdot_curved_cpu_discard(void *opaque) noexcept;
void mathdot_curved_cpu_destroy(void *opaque) noexcept;
}
#endif // MATHDOT_CURVED_CPU_CAPTURE_TEST
#endif
