// Consultas de timestamp en el hilo de render de OpenGLCore. No esperan a la GPU.
#define GL_GLEXT_PROTOTYPES
#include <GL/gl.h>
#include <GL/glext.h>
#include <stdatomic.h>
#include <stdint.h>

enum
{
    MUESTRAS = 1024
};
static GLuint consultas[MUESTRAS][2];
static _Atomic int64_t tiempos[MUESTRAS];
static unsigned siguiente;

static void marca(int id)
{
    if (!glGetString(GL_VERSION))
        return;
    if (id < 0)
    {
        for (unsigned i = 0; i < MUESTRAS; ++i)
            if (consultas[i][0])
            {
                glDeleteQueries(2, consultas[i]);
                consultas[i][0] = 0;
                consultas[i][1] = 0;
                atomic_store(&tiempos[i], 0);
            }
        siguiente = 0;
        return;
    }
    unsigned n = (unsigned)id >> 1;
    if (n >= MUESTRAS)
        return;
    if (!consultas[n][0])
        glGenQueries(2, consultas[n]);
    glQueryCounter(consultas[n][id & 1], GL_TIMESTAMP);
    while (siguiente < n && consultas[siguiente][1])
    {
        GLint listo = 0;
        glGetQueryObjectiv(consultas[siguiente][1], GL_QUERY_RESULT_AVAILABLE, &listo);
        if (!listo)
            break;
        GLuint64 t0 = 0, t1 = 0;
        glGetQueryObjectui64v(consultas[siguiente][0], GL_QUERY_RESULT, &t0);
        glGetQueryObjectui64v(consultas[siguiente][1], GL_QUERY_RESULT, &t1);
        // Cero nanosegundos es válido cuando ambas marcas caen en el mismo tick.
        atomic_store(&tiempos[siguiente++], (int64_t)(t1 - t0) + 1);
    }
}

__attribute__((visibility("default"))) void (*evento(void))(int)
{
    return marca;
}
__attribute__((visibility("default"))) int64_t muestra(int n)
{
    return (n >= 0 && n < MUESTRAS) ? atomic_load(&tiempos[n]) - 1 : -1;
}
