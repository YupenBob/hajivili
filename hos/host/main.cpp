#include "host/desktop.hpp"
#include "core/runtime.hpp"
#include <chrono>
#include <cstdio>
#include <stdexcept>
using namespace hos;
int main(int argc,char **argv)try{
    auto t0=std::chrono::steady_clock::now();
    std::array<std::string,4> paths{};
    std::string dir,shot;
    int scale=2,game=-1,limit=0;
    for(int i=1;i<argc;i++){
        std::string a=argv[i];
        if(a=="--help"){
            std::puts("hos [--scale 1..4] [--saves DIR] [--rom FILE | --rom1..4 FILE] [--game 1..5] [--frames N] [--shot FILE.bmp]");
            return 0;
        }
        if(++i>=argc)throw std::runtime_error("missing argument");
        if(a=="--saves")dir=argv[i];
        else if(a=="--rom")paths[0]=argv[i];
        else if(a.size()==6&&a.substr(0,5)=="--rom"&&a[5]>='1'&&a[5]<='4')paths[a[5]-'1']=argv[i];
        else if(a=="--scale")scale=std::stoi(argv[i]);
        else if(a=="--frames")limit=std::stoi(argv[i]);
        else if(a=="--shot")shot=argv[i];
        else if(a=="--game")game=std::stoi(argv[i])-1;
        else throw std::runtime_error("unknown option");
    }
    if(scale<1||scale>4||game>=Count||game< -1||limit<0)throw std::runtime_error("option out of range");
    Desktop hw(dir,paths,scale);
    Runtime rt(hw);
    Renderer renderer;
    Input input;
    if(game>=0){
        rt.view.selection=game;rt.tick({A,A,A});
        if(game==FC)rt.tick({A,A,A});
    }
    uint64_t origin=hw.micros(),next=origin,frames=0,skipped=0,steps=0,bytes=0,first=0;
    while(hw.events()){
        input.poll(hw.sample(),rt.view.prefs);
        auto now=hw.micros();
        if(now<next&&!limit){SDL_Delay(2);continue;}
        int catchup=0;
        do{
            rt.tick(input.read());++steps;
            next=origin+steps*1000000/60;
        }while(!limit&&next<=now&&++catchup<4);
        if(!limit&&next<=now){origin+=now-next;next=now;}
        bytes+=renderer.render(hw,rt.view)*2;
        if(!frames)first=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-t0).count();
        ++frames;skipped=steps-frames;
        if(limit&&frames>=unsigned(limit))break;
    }
    if(!shot.empty())hw.screenshot(shot.c_str());
    std::printf("SDL frames=%llu ticks=%llu skipped_present=%llu first_present_us=%llu elapsed_us=%llu RGB565_bytes=%llu scene=%d\n",
       (unsigned long long)frames,(unsigned long long)steps,(unsigned long long)skipped,(unsigned long long)first,(unsigned long long)(hw.micros()-origin),(unsigned long long)bytes,int(rt.view.scene));
    return rt.view.scene==Error?2:0;
}catch(const std::exception &e){std::fprintf(stderr,"HOS: %s\n",e.what());return 1;}
