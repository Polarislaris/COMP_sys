/*
 * COMP 554 Project 2: Tiling Matrix Multiplication
 *
 * Implementations (12 configs):
 *   - Conventional: ijk (baseline), jik, ikj, kij, jki, kji
 *   - Tiled, ijk order inside each tile (lecture / proposal design): T = 16, 32, 64
 *   - Tiled, ikj order inside each tile (extension):                 T = 16, 32, 64
 *
 * For every matrix size n:
 *   1. Run each config `reps` times, record median and min wall-clock time
 *      (initialization and verification are NOT timed).
 *   2. Verify each result against the ijk baseline (relative tolerance).
 *   3. Report time / n^3 (ns per inner-loop iteration) and speedup vs ijk.
 *
 * Usage:
 *   ./mm                    # default: 5 reps, n = 50,100,...,750 and 512
 *   ./mm 7                  # 7 reps, default sizes
 *   ./mm 5 256 512 1024     # 5 reps, custom sizes
 *
 * CSV goes to stdout, progress messages go to stderr:
 *   ./mm > results.csv
 *
 * Run a single config only (used by perf.sh to count cache misses per
 * config). Verification and speedup are skipped in this mode:
 *   MM_ONLY=ikj ./mm 1 512
 *   MM_ONLY=tiled_ijk:32 ./mm 1 512
 */
#define _POSIX_C_SOURCE 199309L
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef void (*mm_fn)(const double *a, const double *b, double *c, int n, int T);

#define MIN(x, y) ((x) < (y) ? (x) : (y))

/* ---------------- Conventional loop orders ---------------- */

/* ijk: inner loop: A row-wise (0.25), B column-wise (1.0) -> 1.25 misses/iter */
static void mm_ijk(const double *a, const double *b, double *c, int n, int T) {
    (void)T;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++) {
            double sum = 0.0;
            for (int k = 0; k < n; k++)
                sum += a[i * n + k] * b[k * n + j];
            c[i * n + j] = sum;
        }
}

/* jik: same as ijk -> 1.25 misses/iter */
static void mm_jik(const double *a, const double *b, double *c, int n, int T) {
    (void)T;
    for (int j = 0; j < n; j++)
        for (int i = 0; i < n; i++) {
            double sum = 0.0;
            for (int k = 0; k < n; k++)
                sum += a[i * n + k] * b[k * n + j];
            c[i * n + j] = sum;
        }
}

/* ikj: B row-wise (0.25), C row-wise (0.25) -> 0.5 misses/iter */
static void mm_ikj(const double *a, const double *b, double *c, int n, int T) {
    (void)T;
    for (int i = 0; i < n; i++)
        for (int k = 0; k < n; k++) {
            double r = a[i * n + k];
            for (int j = 0; j < n; j++)
                c[i * n + j] += r * b[k * n + j];
        }
}

/* kij: same as ikj -> 0.5 misses/iter */
static void mm_kij(const double *a, const double *b, double *c, int n, int T) {
    (void)T;
    for (int k = 0; k < n; k++)
        for (int i = 0; i < n; i++) {
            double r = a[i * n + k];
            for (int j = 0; j < n; j++)
                c[i * n + j] += r * b[k * n + j];
        }
}

/* jki: A column-wise (1.0), C column-wise (1.0) -> 2.0 misses/iter */
static void mm_jki(const double *a, const double *b, double *c, int n, int T) {
    (void)T;
    for (int j = 0; j < n; j++)
        for (int k = 0; k < n; k++) {
            double r = b[k * n + j];
            for (int i = 0; i < n; i++)
                c[i * n + j] += a[i * n + k] * r;
        }
}

/* kji: same as jki -> 2.0 misses/iter */
static void mm_kji(const double *a, const double *b, double *c, int n, int T) {
    (void)T;
    for (int k = 0; k < n; k++)
        for (int j = 0; j < n; j++) {
            double r = b[k * n + j];
            for (int i = 0; i < n; i++)
                c[i * n + j] += a[i * n + k] * r;
        }
}

/* ---------------- Tiled (blocked) versions ----------------
 * Outer three loops walk over T x T tiles; inner three loops do a
 * T x T mini matrix multiply in ijk order. MIN() handles the edge
 * tiles when n is not a multiple of T. C must be zeroed first,
 * because partial products from different k-tiles are accumulated.
 * (Fixes the slide's typo: inner loops must increment i1/j1/k1.)
 */
static void mm_tiled_ijk(const double *a, const double *b, double *c, int n, int T) {
    for (int ii = 0; ii < n; ii += T) {
        int ie = MIN(ii + T, n);
        for (int jj = 0; jj < n; jj += T) {
            int je = MIN(jj + T, n);
            for (int kk = 0; kk < n; kk += T) {
                int ke = MIN(kk + T, n);
                for (int i = ii; i < ie; i++)
                    for (int j = jj; j < je; j++) {
                        double sum = c[i * n + j];
                        for (int k = kk; k < ke; k++)
                            sum += a[i * n + k] * b[k * n + j];
                        c[i * n + j] = sum;
                    }
            }
        }
    }
}

/* Same tiling (same ii/jj/kk loops), but ikj order inside each tile:
 * the inner j-loop walks rows of B and C contiguously and has no
 * loop-carried dependency on a single sum, unlike the ijk inner loop.
 * Lets us compare tiled vs. untiled with the SAME inner loop order.
 */
static void mm_tiled_ikj(const double *a, const double *b, double *c, int n, int T) {
    for (int ii = 0; ii < n; ii += T) {
        int ie = MIN(ii + T, n);
        for (int jj = 0; jj < n; jj += T) {
            int je = MIN(jj + T, n);
            for (int kk = 0; kk < n; kk += T) {
                int ke = MIN(kk + T, n);
                for (int i = ii; i < ie; i++)
                    for (int k = kk; k < ke; k++) {
                        double r = a[i * n + k];
                        for (int j = jj; j < je; j++)
                            c[i * n + j] += r * b[k * n + j];
                    }
            }
        }
    }
}

/* ---------------- Experiment configuration ---------------- */

typedef struct {
    const char *name;
    mm_fn fn;
    int tile; /* 0 = not tiled */
} config_t;

static const config_t CONFIGS[] = {
    {"ijk", mm_ijk, 0},         /* baseline, must be first */
    {"jik", mm_jik, 0},
    {"ikj", mm_ikj, 0},
    {"kij", mm_kij, 0},
    {"jki", mm_jki, 0},
    {"kji", mm_kji, 0},
    {"tiled_ijk", mm_tiled_ijk, 16},
    {"tiled_ijk", mm_tiled_ijk, 32},
    {"tiled_ijk", mm_tiled_ijk, 64},
    {"tiled_ikj", mm_tiled_ikj, 16},
    {"tiled_ikj", mm_tiled_ikj, 32},
    {"tiled_ikj", mm_tiled_ikj, 64},
};
#define NCONFIGS ((int)(sizeof(CONFIGS) / sizeof(CONFIGS[0])))

static const int DEFAULT_SIZES[] = {50,  100, 150, 200, 250, 300, 350, 400,
                                    450, 500, 512, 550, 600, 650, 700, 750};
#define NDEFAULT ((int)(sizeof(DEFAULT_SIZES) / sizeof(DEFAULT_SIZES[0])))

/* ---------------- Helpers ---------------- */

static double now_sec(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static int cmp_double(const void *x, const void *y) {
    double a = *(const double *)x, b = *(const double *)y;
    return (a > b) - (a < b);
}

static double *alloc_matrix(int n) {
    double *m = malloc((size_t)n * n * sizeof(double));
    if (!m) {
        fprintf(stderr, "malloc failed for n=%d\n", n);
        exit(1);
    }
    return m;
}

/* Max relative error between c and reference */
static double max_rel_err(const double *c, const double *ref, int n) {
    double worst = 0.0;
    for (long idx = 0; idx < (long)n * n; idx++) {
        double denom = fabs(ref[idx]) > 1e-12 ? fabs(ref[idx]) : 1.0;
        double e = fabs(c[idx] - ref[idx]) / denom;
        if (e > worst) worst = e;
    }
    return worst;
}

/* ---------------- Main ---------------- */

int main(int argc, char **argv) {
    int reps = 5;
    int nsizes = NDEFAULT;
    int *sizes = (int *)DEFAULT_SIZES;

    if (argc >= 2) reps = atoi(argv[1]);
    if (reps < 1) reps = 1;
    if (argc >= 3) {
        nsizes = argc - 2;
        sizes = malloc(nsizes * sizeof(int));
        for (int s = 0; s < nsizes; s++) sizes[s] = atoi(argv[s + 2]);
    }

    /* Optional single-config filter: MM_ONLY=name or MM_ONLY=name:tile */
    const char *only = getenv("MM_ONLY");
    char only_name[32] = "";
    int only_tile = -1; /* -1 = any tile */
    if (only && *only) {
        const char *colon = strchr(only, ':');
        size_t len = colon ? (size_t)(colon - only) : strlen(only);
        if (len >= sizeof(only_name)) len = sizeof(only_name) - 1;
        memcpy(only_name, only, len);
        only_name[len] = '\0';
        if (colon) only_tile = atoi(colon + 1);
    }

    const double TOL = 1e-9;
    double *times = malloc(reps * sizeof(double));

    printf("n,impl,tile,median_s,min_s,ns_per_iter,speedup_vs_ijk,max_rel_err,verified\n");

    for (int s = 0; s < nsizes; s++) {
        int n = sizes[s];
        double *a = alloc_matrix(n), *b = alloc_matrix(n);
        double *c = alloc_matrix(n), *ref = alloc_matrix(n);

        /* Identical input data for every config (fixed seed) */
        srand(554);
        for (long idx = 0; idx < (long)n * n; idx++) {
            a[idx] = (double)rand() / RAND_MAX;
            b[idx] = (double)rand() / RAND_MAX;
        }

        double base_median = NAN; /* stays NAN if ijk is filtered out */
        int have_ref = 0;
        double n3 = (double)n * n * n;

        for (int cfg = 0; cfg < NCONFIGS; cfg++) {
            const config_t *C = &CONFIGS[cfg];
            if (only_name[0] &&
                (strcmp(C->name, only_name) != 0 ||
                 (only_tile >= 0 && C->tile != only_tile)))
                continue;
            fprintf(stderr, "n=%4d  %-10s T=%-3d ... ", n, C->name, C->tile);

            for (int r = 0; r < reps; r++) {
                memset(c, 0, (size_t)n * n * sizeof(double)); /* not timed */
                double t0 = now_sec();
                C->fn(a, b, c, n, C->tile);
                double t1 = now_sec();
                times[r] = t1 - t0;
            }

            /* c now holds the result of the last rep */
            double err = 0.0;
            const char *status = "PASS";
            if (cfg == 0) {
                memcpy(ref, c, (size_t)n * n * sizeof(double));
                have_ref = 1;
            } else if (have_ref) {
                err = max_rel_err(c, ref, n);
                if (err > TOL) status = "FAIL";
            } else {
                err = NAN; /* MM_ONLY mode: no baseline to compare with */
                status = "SKIP";
            }

            qsort(times, reps, sizeof(double), cmp_double);
            double median = (reps % 2) ? times[reps / 2]
                                       : 0.5 * (times[reps / 2 - 1] + times[reps / 2]);
            double tmin = times[0];
            if (cfg == 0) base_median = median;

            printf("%d,%s,%d,%.6f,%.6f,%.4f,%.4f,%.3e,%s\n", n, C->name, C->tile,
                   median, tmin, median / n3 * 1e9, base_median / median, err,
                   status);
            fflush(stdout);
            fprintf(stderr, "%.4f s  %s\n", median, status);
        }
        free(a); free(b); free(c); free(ref);
    }
    free(times);
    return 0;
}
