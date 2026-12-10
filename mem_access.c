#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

int main() {
    pid_t pid = fork();
    if (pid == -1) {
        perror("fork");
        exit(EXIT_FAILURE);
    } else if (pid == 0) {
        // Child process
        char *message = "Hello from child!";
        printf("Child process memory: %p\n", message);
        sleep(2); // Let the parent read before exiting
        exit(EXIT_SUCCESS);
    } else {
        // Parent process
        wait(NULL);
        char *child_memory;
        printf("Parent process trying to access child memory...");
        // This is a simplified example and does not actually access child memory
        printf("Parent process memory: %p\n", &child_memory);
        exit(EXIT_SUCCESS);
    }
    return 0;
}