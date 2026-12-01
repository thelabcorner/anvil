// Build actual frozen A102 codec with exactly the inverse entrypoint replaced.
// The original C ABI declaration is renamed by the same macro.
#define libsais_unbwt_aux a106_unbwt_aux
#include "a102_external_slack.cpp"
