#include <string.h>
#include <stdio.h>
#include <math.h>
#include <stdlib.h>
#include <limits.h>
#include <stdint.h>
#include <time.h>
#include <sys/time.h>
#include <sys/types.h>

#define TICKS_PER_SECOND 1000000.0	/* One million ticks per second i.e. 1 usec per tick */

/*** Key changes:
 1. Changed calculation of bytes per int to bytes per pointer.  Corrects
    cache calculations where the size of a pointer != size of an int.
 2. Added option (FISHER_YATES_SHUFFLE) to scramble cache accesses.  Without this
    option, cache accesses are sequential.
 3. Changed output heading to read "Size (bytes)    Runtime (seconds)"
***/

typedef struct Node { struct Node *next; } Node;
static Node *volatile sink;

int main(int argc, char **argv)
{
	/*** This is the start of the variables you can play with... ***/
    int size = 1024;			/* The minimum cache size tested for. */
	int maxSize = pow(2, 25);	/* maximum cache size tested for is 256 MB = 8 bytes per pointer * 2^25 ints */
    int number_of_trials = 10;	/* How many trials to run to look for the minimum time. */
    int iterations = 1000000;	/* perform one million accesses per test */
	if (argc != 3 || (strcmp(argv[1],"0") && strcmp(argv[1],"1")) ||
        (strcmp(argv[2],"0") && strcmp(argv[2],"1") && strcmp(argv[2],"8"))) {
        fprintf(stderr, "Usage: %s SHUFFLE(0|1) STRIDE(0|1|8)\n", argv[0]);
        return 2;
    }
    int FISHER_YATES_SHUFFLE = atoi(argv[1]);   /* 0 = no shuffle, 1 = shuffle */
	/*** ... and this is the end of the variable you can play with. ***/
	
    int i, j, k;
    Node *next;
    struct timeval timer_start, timer_end;
    double start, finish, time, lowest_time;

	int node_bytes;
    int stride = atoi(argv[2]); /* The stride is basically how much space we skip between 
					 elements in the array.  If we increase the stride, we would
					 reduce the amount of spatial reuse. */
	
	/* In accessing the cache we will be storing pointers to ints.  So, we need
	   to know the number of bytes per pointer to an int... */
	node_bytes = sizeof(Node);
	

    /* to get around timer inaccuracies, we perform each test multiple
       times and take the lowest time */

    /* run through all of the sizes of arrays */
	
	
    while (size <= maxSize) /* We do this to limit the number of tests we do */
    {
	/* We will be doubling 'size' every iteration.  To help generate several
	 more samples, we split the range from the last_size to this size.  We
	 calculate three points (plus one for the current size) that are the 
	 array sizes that we are going to check */
	int last_size = size/2;
	int size_delta = size-last_size;
	int quarter_of_delta = size_delta/4;
	int first_quarter = last_size+(1*quarter_of_delta);
	int half = last_size+(2*quarter_of_delta);
	int three_quarters = last_size+(3*quarter_of_delta);
	int points[] = {first_quarter, half, three_quarters, size};
	int num_array_indices;

	/* test each array size */	
for (i = 0; i < 4; i++)
	{
	    int test_size = points[i];
		
		/* We allocate a piece of memory that is the size of the largest test
		 we will run.  This gives us a large block of valid addresses we can
		 use in our cache experiments. */
		
	    Node *test_array = malloc(sizeof(*test_array) * test_size);
        /* Zero stride is a single self-loop. Shuffle of one node is a no-op. */
        num_array_indices = stride ? test_size / stride : 1;
        int *test_array_index = malloc(sizeof(int) * num_array_indices);
        if (!test_array || !test_array_index) {
            fprintf(stderr, "Allocation failed for %d elements\n", test_size);
            free(test_array);
            free(test_array_index);
            return 1;
        }
        for (j = 0; j < num_array_indices; ++j)
            test_array_index[j] = j * stride;

        if (FISHER_YATES_SHUFFLE) {
            for (j = num_array_indices - 1; j > 0; --j) {
                int r = rand() % (j + 1);
                int tmp = test_array_index[j];
                test_array_index[j] = test_array_index[r];
                test_array_index[r] = tmp;
            }
        }
        for (j = 0; j < num_array_indices; ++j) {
            int target = test_array_index[(j + 1) % num_array_indices];
            test_array[test_array_index[j]].next = &test_array[target];
        }

        double samples[number_of_trials];
        lowest_time = 1000.0;
		
		/* To help get more stable resuts, we run the test number_of_trials 
		 times in order to remove outliers in timing the runs. */
	    for (k=0;k<number_of_trials;k++)
	    {
		/* iterate through the array */
			next = &test_array[0];
			
		/* get the time we start */
		gettimeofday(&timer_start, NULL);
		
		/***********************************************************************
		 This is the raison d'etre of the application.  We use the elements in
		 the array as the address to the next element in the array.
		 
		 We expect this to perform at least one memory access per cycle.  The
		 access will be as wide as a pointer to an int.
		 **********************************************************************/
		for (j=0;j<iterations;j++)
		    next = next->next;
			
		/* get the time we stop */	
		gettimeofday(&timer_end, NULL);
        sink = next;

		/* convert the time to a number we can understand i.e. seconds */
		start = timer_start.tv_sec + (timer_start.tv_usec/TICKS_PER_SECOND);
		finish = timer_end.tv_sec + (timer_end.tv_usec/TICKS_PER_SECOND);
		time = finish-start;
        samples[k] = time;
		if (time < lowest_time)
		    lowest_time = time;
	    }

		/* Print out the cache size 'points[i]' being tested (in bytes) and the time to perform 'iterations' accesses in seconds. */
		for (k=0; k<number_of_trials; ++k)
            printf("%d,%d,%d,%d,%.9f\n", FISHER_YATES_SHUFFLE, stride,
                   points[i]*node_bytes, k+1, samples[k]);
        fprintf(stderr, " %10d\t %1.8f\n", points[i]*node_bytes, lowest_time);

	    free(test_array);
		free(test_array_index);
	}
	size*=2; /* Let's double the size of the arrays we use on the next pass. */
    }
    return 0;
}
