/* costo_histograma.c — ¿cuánto tarda el procesador en hacer el histograma que necesita el control de la luz?
 *
 * Mide, en C sencillo (sin trucos), el tiempo por cuadro de:
 *   completo        : mirar los 1 049 088 pixeles de un cuadro de 1366x768
 *   uno de cada 16  : mirar solo 1 de cada 4 columnas y 1 de cada 4 filas
 * El cuadro es ruido generado aquí mismo: no lee ni captura nada.
 *
 * Compilar:  clang -O2 -o costo_histograma.exe costo_histograma.c
 */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <time.h>

#define ANCHO 1366
#define ALTO 768

static double ahora(void) { struct timespec t; timespec_get(&t, TIME_UTC); return t.tv_sec + t.tv_nsec * 1e-9; }

static uint64_t histograma(const uint8_t *img, int paso, uint32_t *h) {
    for (int i = 0; i < 256; i++) h[i] = 0;
    for (int y = paso / 2; y < ALTO; y += paso) {
        const uint8_t *fila = img + (size_t)y * ANCHO * 3;
        for (int x = paso / 2; x < ANCHO; x += paso) {
            uint8_t r = fila[3 * x], g = fila[3 * x + 1], b = fila[3 * x + 2];
            uint8_t m = r > g ? r : g;                 /* el canal más brillante del pixel */
            if (b > m) m = b;
            h[m]++;
        }
    }
    uint64_t s = 0;
    for (int i = 0; i < 256; i++) s += (uint64_t)h[i] * i;
    return s;
}

int main(void) {
    uint8_t *img = malloc((size_t)ANCHO * ALTO * 3);
    uint32_t h[256], semilla = 20261128u;
    for (size_t i = 0; i < (size_t)ANCHO * ALTO * 3; i++) { semilla = semilla * 1664525u + 1013904223u; img[i] = semilla >> 24; }
    int pasos[2] = {1, 4}, vueltas = 600;
    const char *nombres[2] = {"completo", "uno_de_cada_16"};
    volatile uint64_t suma = 0;
    for (int k = 0; k < 2; k++) {
        double mejor = 1e9;
        for (int rep = 0; rep < 5; rep++) {            /* se repite 5 veces y se toma la mejor y se informa */
            double t0 = ahora();
            for (int v = 0; v < vueltas; v++) { img[v] ^= 1; suma += histograma(img, pasos[k], h); }
            double ms = 1000.0 * (ahora() - t0) / vueltas;
            if (ms < mejor) mejor = ms;
        }
        printf("%s ms_por_cuadro=%.5f\n", nombres[k], mejor);
    }
    printf("control=%llu\n", (unsigned long long)suma);
    free(img);
    return 0;
}
