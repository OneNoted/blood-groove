function initializeEditor(project){
    const engine=createMontageEngine(project,data.preview)
    const audio=byId("mixAudio"),strip=byId("mixStrip"),list=byId("clipList")
    const past=[],future=[],fields=["gain","fade_in","fade_out","join"]
    let mix,active=0,frame=0
    const note=(message,error=false)=>{
        show("editMessage",message)
        byId("editMessage").dataset.error=String(error)
    }
    const click=(id,fn)=>listen(id,"click",fn)
    const pressed=(id,state)=>byId(id).setAttribute("aria-pressed",state)
    const setURL=(id,blob)=>{
        const link=byId(id)
        if(link.href) URL.revokeObjectURL(link.href)
        link.href=URL.createObjectURL(blob)
    }
    function drawMix(){
        const canvas=byId("mixWave"),ctx=canvas.getContext("2d")
        const scale=Math.min(3,devicePixelRatio||1)
        const width=canvas.width=strip.clientWidth*scale,height=canvas.height=strip.clientHeight*scale
        const x=position=>width*position/mix.length
        const cuts=mix.edit.cuts
        for(let i=0;i<cuts.length;i++){
            const l=x(mix.clock[i]),r=x(mix.clock[i+1])
            ctx.fillStyle=i===active?"#463328":i%2?"#1f3938":"#152d2d"
            ctx.fillRect(l,0,r-l,height)
            ctx.fillStyle="#f1ca9f20"
            ctx.fillRect(l,0,x(cuts[i].join),height)
        }
        ctx.fillStyle="#a9dbc9"
        const step=2*width/mix.peaks.length
        for(let i=0;i<mix.peaks.length;i+=2){
            const hi=mix.peaks[i+1],lo=mix.peaks[i]
            const at=step*i/2
            ctx.fillStyle=at>=x(mix.clock[active])&&at<x(mix.clock[active+1])?"#ffc482":"#96dbcd"
            ctx.fillRect(at,height*(.5-hi/71000),Math.max(1,step),Math.max(1,(hi-lo)*height/71000))
        }
        for(let i=0;i<cuts.length;i++){
            const l=x(mix.clock[i]),r=x(mix.clock[i+1])
            ctx.fillStyle=i===active?"#ffac68":"#7bbeb5"
            ctx.fillRect(l,0,r-l,2*scale)
            ctx.fillRect(l,0,scale,height)
            if(r-l<32*scale) continue
            ctx.fillStyle="#0f171b"
            ctx.fillRect(l+scale,2*scale,26*scale,16*scale)
            ctx.fillStyle=i===active?"#ffbc81":"#d0ece2"
            ctx.font=11*scale+"px monospace"
            ctx.fillText(String(i+1).padStart(2,"0"),l+5*scale,14*scale)
        }
    }
    function progress(){
        const at=Math.min(mix.length,Math.round(audio.currentTime*rate))
        byId("mixHead").style.left=100*at/mix.length+"%"
        strip.setAttribute("aria-valuenow",at)
        if(document.activeElement!==byId("mixAt")) byId("mixAt").value=at
        show("mixClock",time(at)+" / "+time(mix.length))
        const trace=engine.trace(at)
        show("mixOrigin",trace?"Clip "+(trace.index+1)+" · Source "+number(trace.sample):"End of mix")
    }
    function tickMix(){
        progress()
        if(!audio.paused) frame=requestAnimationFrame(tickMix)
    }
    function seekMix(sample){
        audio.currentTime=clamp(sample,0,mix.length)/rate
        progress()
    }
    function inspect(index,focus){
        active=index
        const cuts=mix.edit.cuts,clip=cuts[index]
        show("clipName","Clip "+(index+1)+" of "+cuts.length)
        for(const id of fields) byId(id).value=clip[id]
        byId("mixTitle").value=mix.edit.title
        byId("join").disabled=byId("moveEarlier").disabled=index===0
        byId("moveLater").disabled=index===cuts.length-1
        byId("removeClip").disabled=cuts.length===1
        byId("undo").disabled=!past.length
        byId("redo").disabled=!future.length
        pressed("reverse",clip.reverse)
        Array.from(list.children).forEach((el,i)=>el.setAttribute("aria-current",i===index))
        const item=list.children[index]
        if(item.offsetLeft<list.scrollLeft||item.offsetLeft+item.offsetWidth>list.scrollLeft+list.clientWidth)
            list.scrollLeft=item.offsetLeft-20
        if(focus){
            audio.pause()
            seekMix(mix.clock[index])
            select(clip.start,clip.end)
        }
        drawMix()
    }
    function display(result,index,focus){
        audio.pause()
        mix=result
        setURL("saveMix",mix.audio)
        setURL("saveEdit",new Blob([JSON.stringify(mix.edit,null,2)+"\n"],{type:"application/json"}))
        audio.src=byId("saveMix").href
        strip.setAttribute("aria-valuemax",mix.length)
        byId("mixAt").max=mix.length
        list.replaceChildren()
        mix.edit.cuts.forEach((clip,i)=>{
            const button=element("button","")
            button.append(element("b",String(i+1).padStart(2,"0")),element("span",(clip.reverse?"← ":"")+time(clip.end-clip.start)))
            button.title="Source "+clip.start+" to "+clip.end+" · Output "+mix.clock[i]
            button.onclick=()=>inspect(i,true)
            list.append(button)
        })
        show("mixInfo",number(mix.length)+" samples · "+pair.length+" ch preview · "+project.channels+" ch master")
        inspect(index,focus)
        progress()
    }
    const snapshot=()=>({edit:mix.edit,index:active})
    function update(edit,index,message){
        try{
            const next=engine.render(edit)
            past.push(snapshot())
            if(past.length>64) past.shift()
            future.length=0
            display(next,index,true)
            note(message)
        }catch(error){
            inspect(active,false)
            note(error.message,true)
        }
    }
    function change(next,index=active,message="Clip updated."){
        const edit=structuredClone(mix.edit)
        next(edit.cuts,edit.cuts[active],edit)
        update(edit,index,message)
    }
    function restore(from,to){
        if(!from.length) return
        to.push(snapshot())
        const {edit,index}=from.pop()
        display(engine.render(edit),index,true)
        note("Previous decisions restored.")
    }
    function reorder(step){
        const index=active+step
        change((cuts,c)=>{
            cuts.splice(active,1)
            cuts.splice(index,0,c)
            cuts[0].join=0
        },index,"Moved clip. The first clip always starts without overlap.")
    }
    function scrub(event){
        const rect=strip.getBoundingClientRect()
        seekMix(Math.round((event.clientX-rect.left)*mix.length/rect.width))
    }
    strip.onpointerdown=e=>{strip.setPointerCapture(e.pointerId);scrub(e)}
    strip.onpointermove=e=>{if(strip.hasPointerCapture(e.pointerId)) scrub(e)}
    strip.onkeydown=e=>{
        const at=Math.round(audio.currentTime*rate),step=e.shiftKey?1:Math.round(rate*.1)
        if(e.key===" ") byId("mixPlay").click()
        else if(e.key==="ArrowLeft") seekMix(at-step)
        else if(e.key==="ArrowRight") seekMix(at+step)
        else if(e.key==="Home") seekMix(0)
        else return
        e.preventDefault()
        e.stopPropagation()
    }
    audio.volume=Number(byId("volume").value)/100
    listen("volume","input",()=>audio.volume=Number(byId("volume").value)/100)
    click("mixPlay",async()=>{
        if(!audio.paused) return audio.pause()
        halt()
        try{await audio.play()}catch(e){if(e.name!=="AbortError") note("Playback unavailable. Download Preview WAV.",true)}
    })
    audio.onplay=()=>{show("mixPlay","Pause mix");cancelAnimationFrame(frame);tickMix()}
    audio.onpause=()=>{show("mixPlay","Play mix");cancelAnimationFrame(frame);progress()}
    audio.onseeked=progress
    audio.ontimeupdate=progress
    click("mixLoop",()=>{audio.loop=!audio.loop;pressed("mixLoop",audio.loop)})
    listen("mixAt","focus",()=>audio.pause())
    listen("mixAt","change",()=>{
        const at=byId("mixAt").valueAsNumber
        if(Number.isInteger(at)&&at>=0&&at<=mix.length) seekMix(at)
        else note("Use a whole sample inside the mix.",true)
    })
    for(const action of ["splitHere","trimStart","trimEnd"]){
        click(action,()=>{
            audio.pause()
            const at=byId("mixAt").valueAsNumber
            if(!(at>0&&at<mix.length)) return note("Choose a point inside the mix.",true)
            try{
                const cuts=action==="splitHere"?engine.split(at):action==="trimStart"?engine.slice(at,mix.length):engine.slice(0,at)
                if(cuts.length===mix.edit.cuts.length&&action==="splitHere") return note("There is already a split here.")
                const index=action==="splitHere"?Math.min(engine.trace(at).index+1,cuts.length-1):0
                update({...mix.edit,cuts},index,action==="splitHere"?"Split at sample "+number(at)+".":"Trimmed the mix.")
            }catch(error){note(error.message,true)}
        })
    }
    click("appendClip",()=>change(cuts=>cuts.push({start,end}),mix.edit.cuts.length,"Selection appended."))
    click("replaceClip",()=>change((cuts,c)=>Object.assign(c,{start,end}),active,"Replaced from source selection."))
    click("quietEdges",()=>{
        const radius=Math.ceil(rate*.003),mid=Math.floor((start+end-1)/2)
        const a=engine.quiet(start,Math.max(range.start,start-radius),Math.min(mid,start+radius),false)
        const b=engine.quiet(end,Math.max(mid+1,end-radius),Math.min(range.end,end+radius),true)
        select(a,b)
        note("Selection snapped to quiet edges within 3 ms. Replace or append to keep it.")
    })
    for(const id of fields) listen(id,"change",()=>change((cuts,c)=>c[id]=byId(id).valueAsNumber))
    listen("mixTitle","change",()=>change((cuts,c,edit)=>edit.title=byId("mixTitle").value,active,"Title updated."))
    click("reverse",()=>change((cuts,c)=>c.reverse=!c.reverse))
    click("moveEarlier",()=>reorder(-1))
    click("moveLater",()=>reorder(1))
    click("duplicate",()=>change((cuts,c)=>cuts.splice(active+1,0,{...c}),active+1,"Duplicated clip."))
    click("removeClip",()=>change(cuts=>{
        cuts.splice(active,1)
        cuts[0].join=0
    },Math.min(active,mix.edit.cuts.length-2),"Removed clip."))
    click("undo",()=>restore(past,future))
    click("redo",()=>restore(future,past))
    click("openEdit",()=>byId("openFile").click())
    listen("openFile","change",async e=>{
        const file=e.target.files[0]
        if(!file) return
        e.target.value=""
        if(file.size>1048576) return note("Use an edit list up to 1 MiB.",true)
        try{update(JSON.parse(await file.text()),0,"Opened list.")}
        catch{note("Could not read the edit list. Choose a JSON file.",true)}
    })
    display(engine.render(project.edit),0,false)
    new ResizeObserver(drawMix).observe(strip)
}

try{initializeEditor(data.editor)}
catch(error){show("editor","Mixing is unavailable. Use a browser with WebAssembly support.")}
