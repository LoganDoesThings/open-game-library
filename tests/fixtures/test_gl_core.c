/* Synthetic libretro OpenGL core; draws a red 2x2 frame. */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
struct info { const char *name, *version, *extensions; bool fullpath, block; };
struct geometry { unsigned w,h,mw,mh; float aspect; };
struct timing { double fps, rate; };
struct av { struct geometry geometry; struct timing timing; };
struct game { const char *path; const void *data; size_t size; const char *meta; };
struct hw {
    unsigned type; void (*reset)(void); uintptr_t (*framebuffer)(void);
    void *(*proc)(const char *); bool depth,stencil,bottom_left;
    unsigned major,minor; bool cache; void (*destroy)(void); bool debug;
};
static bool (*env)(unsigned,void *);
static void (*video)(const void *,unsigned,unsigned,size_t);
static struct hw request;
static void (*bind_fbo)(unsigned,unsigned);
static void (*clear_color)(float,float,float,float);
static void (*clear)(unsigned);
static void reset(void){
    bind_fbo=request.proc("glBindFramebuffer");
    clear_color=request.proc("glClearColor");
    clear=request.proc("glClear");
    printf("Synthetic GL context reset\n"); fflush(stdout);
}
static void destroy(void){printf("Synthetic GL context destroyed\n"); fflush(stdout);}
void retro_set_environment(bool (*f)(unsigned,void *)){env=f;}
void retro_set_video_refresh(void (*f)(const void *,unsigned,unsigned,size_t)){video=f;}
void retro_set_audio_sample(void (*f)(int16_t,int16_t)){(void)f;}
void retro_set_audio_sample_batch(size_t (*f)(const int16_t *,size_t)){(void)f;}
void retro_set_input_poll(void (*f)(void)){(void)f;}
void retro_set_input_state(int16_t (*f)(unsigned,unsigned,unsigned,unsigned)){(void)f;}
unsigned retro_api_version(void){return 1;}
void retro_get_system_info(struct info *i){*i=(struct info){"Synthetic OpenGL core","1","test",true,false};}
void retro_get_system_av_info(struct av *a){*a=(struct av){{2,2,2,2,1.0f},{60.0,44100.0}};}
void retro_init(void){}
void retro_deinit(void){}
bool retro_load_game(const struct game *g){
    request=(struct hw){getenv("SAVEPOINT_TEST_VULKAN") ? 6u : 3u,reset,0,0,true,true,true,3,3,false,destroy,false};
    return g && g->path && env(14,&request);
}
void retro_unload_game(void){}
void *retro_get_memory_data(unsigned id){(void)id;return 0;}
size_t retro_get_memory_size(unsigned id){(void)id;return 0;}
void retro_run(void){
    if(!bind_fbo || !clear_color || !clear) return;
    bind_fbo(0x8d40,(unsigned)request.framebuffer());
    clear_color(1.0f,0.0f,0.0f,1.0f); clear(0x4000);
    video((const void*)-1,2,2,0);
}
