/* Minimal synthetic core for testing the frontend; no third-party game data. */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
struct info { const char *name, *version, *extensions; bool fullpath, block; };
struct geometry { unsigned w,h,mw,mh; float aspect; };
struct timing { double fps, rate; };
struct av { struct geometry geometry; struct timing timing; };
struct game { const char *path; const void *data; size_t size; const char *meta; };
struct variable { const char *key; const char *value; };
static bool (*env)(unsigned,void *);
static void (*video)(const void *,unsigned,unsigned,size_t);
static void (*sample)(int16_t,int16_t);
static size_t (*batch)(const int16_t *,size_t);
static void (*poll)(void);
static int16_t (*input)(unsigned,unsigned,unsigned,unsigned);
static unsigned char save_data[4] = {1,2,3,4};
void retro_set_environment(bool (*f)(unsigned,void *)){ env=f; }
void retro_set_video_refresh(void (*f)(const void *,unsigned,unsigned,size_t)){ video=f; }
void retro_set_audio_sample(void (*f)(int16_t,int16_t)){ sample=f; }
void retro_set_audio_sample_batch(size_t (*f)(const int16_t *,size_t)){ batch=f; }
void retro_set_input_poll(void (*f)(void)){ poll=f; }
void retro_set_input_state(int16_t (*f)(unsigned,unsigned,unsigned,unsigned)){ input=f; }
unsigned retro_api_version(void){ return 1; }
void retro_get_system_info(struct info *i){ *i=(struct info){"Test core","1","test",true,false}; }
void retro_get_system_av_info(struct av *a){ *a=(struct av){{2,2,2,2,1.0f},{60.0,44100.0}}; }
void retro_init(void){ static const struct variable options[]={{"desmume_num_cores", "CPU cores; 1|2|4"},{"desmume_use_external_bios", "External BIOS; disabled|enabled"},{"rpcs3_renderer", "Renderer; vulkan|opengl"},{"xemu_renderer", "Renderer; vulkan|opengl"},{NULL,NULL}}; env(16,(void *)options); }
void retro_deinit(void){}
bool retro_load_game(const struct game *g){ unsigned pixel=2; const char *assets=NULL; return !getenv("SAVEPOINT_TEST_REJECT") && g && g->path && env(10,&pixel) && env(30,&assets) && assets; }
void retro_unload_game(void){}
void *retro_get_memory_data(unsigned id){ return id==0 ? save_data : NULL; }
size_t retro_get_memory_size(unsigned id){ return id==0 ? sizeof(save_data) : 0; }
void retro_run(void){ static uint16_t frame[4]={0xf800,0x07e0,0x001f,0xffff}; static int16_t sound[4]={0,0,0,0}; struct variable option={"desmume_num_cores",NULL}; if (env(15,&option) && option.value) save_data[1]=(unsigned char)atoi(option.value); poll(); (void)input(0,1,0,0); video(frame,2,2,4); batch(sound,2); save_data[0]++; if (getenv("SAVEPOINT_TEST_SHUTDOWN")) env(7,NULL); }
