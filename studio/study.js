"use strict"
const byId=id=>document.getElementById(id)
const show=(id,text)=>byId(id).textContent=text
const data=JSON.parse(byId("study").textContent)
const {options,levels,packets,marks}=data
const {range,pair,title}=options
const {rate,bits,channels,waveform}=levels
const count=range.end-range.start
const stereo=channels.length===2
const timeline=byId("timeline")
const number=n=>n.toLocaleString("en-US")
const fixed=n=>n===null?"−∞":n.toFixed(2)
const clamp=(n,lo,hi)=>Math.min(hi,Math.max(lo,n))
const percent=n=>(n-range.start)*100/count+"%"
const labels=pair.map((channel,i)=>stereo&&pair[0]===0&&pair[1]===1?["L","R"][i]:channel+"")
const time=sample=>{
    const ms=Math.round(1000*sample/rate)
    return Math.floor(ms/60000)+":"+String(Math.floor(ms/1000)%60).padStart(2,"0")+"."+String(ms%1000).padStart(3,"0")
}
const element=(tag,text,klass)=>{
    const node=document.createElement(tag)
    node.textContent=text
    if(klass) node.className=klass
    return node
}
const listen=(id,event,handler)=>byId(id).addEventListener(event,handler)
const describe=message=>show("notice",message)
let start=range.start,end=range.end,cursor=start,index=-1,loop=false,monitor=0
let auditionGain=1,reviewProgress=()=>{},rehearsalProgress=()=>{}
let context,buffer,source,volume,origin,initial,raf,request=0

function sleeve(){
    if(data.image){
        const thumb=byId("thumbnail")
        thumb.onload=()=>{byId("coverButton").hidden=false;byId("sleeve").hidden=true}
        thumb.onerror=()=>describe("The embedded picture could not be displayed.")
        thumb.src="data:"+data.image.media+";base64,"+data.image.bytes
        listen("coverButton","click",()=>{
            byId("fullArt").src=thumb.src
            show("imageSize",data.image.width+" × "+data.image.height)
            byId("coverDialog").showModal()
        })
    }
    const ctx=byId("sleeve").getContext("2d")
    ctx.fillStyle="#ffab61"
    ctx.fillRect(0,0,400,400)
    ctx.fillStyle="#f5643f"
    ctx.beginPath()
    ctx.arc(283,108,170,0,Math.PI*2)
    ctx.fill()
    ctx.save()
    ctx.translate(167,247)
    ctx.rotate(-0.49)
    ctx.fillStyle="#102a2a"
    ctx.beginPath()
    ctx.ellipse(0,0,212,159,0,0,Math.PI*2)
    ctx.fill()
    for(let i=0;i<32;i++){
        ctx.beginPath()
        ctx.strokeStyle=i%4?"#397770":"#a8e4ba"
        ctx.lineWidth=i%4?1.6:2.1
        ctx.ellipse(0,0,207-i*4,154-i*3,0,0,Math.PI*2)
        ctx.stroke()
    }
    ctx.fillStyle="#f6e8aa"
    ctx.beginPath()
    ctx.ellipse(0,0,77,57,0,0,Math.PI*2)
    ctx.fill()
    ctx.fillStyle="#172427"
    ctx.beginPath()
    ctx.arc(0,0,8,0,Math.PI*2)
    ctx.fill()
    ctx.restore()
    ctx.fillStyle="#d4eaa4"
    ctx.beginPath()
    ctx.moveTo(252,39)
    ctx.quadraticCurveTo(340,48,384,145)
    ctx.quadraticCurveTo(279,140,252,39)
    ctx.fill()
    let seed=1
    for(let i=0;i<39000;i++){
        seed=seed*16807%2147483647
        const x=seed%400
        seed=seed*16807%2147483647
        ctx.fillStyle=i%2?"#fff1c427":"#092a3021"
        ctx.fillRect(x,seed%400,1.3,1.3)
    }
}

function draw(){
    const canvas=byId("wave"),ctx=canvas.getContext("2d")
    const w=timeline.clientWidth,h=timeline.clientHeight
    const scale=Math.min(3,window.devicePixelRatio||1)
    canvas.width=w*scale
    canvas.height=h*scale
    ctx.scale(scale,scale)
    const top=30,bottom=packets.length?36:14,lane=(h-top-bottom)/channels.length
    const ticks=w>=960?8:w>=480?4:2
    ctx.font="11px monospace"
    for(let i=0;i<=ticks;i++){
        const x=i*w/ticks
        ctx.fillStyle="#91a4a1"
        ctx.textAlign=i===0?"left":i===ticks?"right":"center"
        ctx.fillText(time(count*i/ticks),x,16)
        ctx.fillStyle="#263237"
        ctx.fillRect(Math.floor(x),top,1,h-top-14)
    }
    const full=2**(bits-1)
    if(mapVisible) renderMap(ctx,w,top,h-bottom)
    else waveform.forEach((columns,c)=>{
        const mid=top+lane*(c+.5)
        ctx.fillStyle="#384549"
        ctx.fillRect(0,Math.floor(mid),w,1)
        const height=lane*.485/full
        for(const [color,rms] of [[c?"#499998":"#60b59e",false],[c?"#98dcd8":"#b9ecd3",true]]){
            ctx.fillStyle=color
            for(const col of columns){
                const x=Math.floor(w*(col.start-range.start)/count)
                const x2=Math.ceil(w*(col.end-range.start)/count)
                const y1=mid-height*(rms?col.rms:col.maximum)
                const y2=mid-height*(rms?-col.rms:col.minimum)
                ctx.fillRect(x,y1,Math.max(1,x2-x),Math.max(1,y2-y1))
            }
        }
        ctx.fillStyle="#bdd2cf"
        ctx.textAlign="left"
        ctx.fillText(labels[c],6,top+lane*c+13)
    })
    for(const entry of marks.endpoints){
        ctx.fillStyle="#ff805f"
        ctx.fillRect((entry.start-range.start)*w/count,top+entry.channel*lane,2,7)
    }
    if(packets.length){
        for(const {packet:p} of packets){
            const a=Math.max(0,(p.start-range.start)*w/count)
            const b=Math.min(w,(p.start+p.count-range.start)*w/count)
            ctx.fillStyle=p.assignment<8?"#415d62":p.assignment===10?"#a48b6c":"#567972"
            ctx.fillRect(a,h-26,Math.max(.5,b-a-1),10)
        }
    }
}

function levelsPanel(){
    const width=db=>clamp(100+(db??-60)*100/60,0,100)+"%"
    channels.forEach((ch,c)=>{
        const line=element("div","","meter")
        const track=element("div","","track")
        const bar=element("i","")
        bar.style.width=width(ch.rms_db)
        track.style.setProperty("--peak",width(ch.peak_db))
        track.append(bar)
        track.title="First peak at sample "+number(ch.peak_at)
        line.append(element("strong",labels[c]),track,element("b",fixed(ch.peak_db)),element("span",fixed(ch.rms_db)+" RMS"))
        byId("meters").append(line)
    })
    const s=levels.stereo
    show("phase",s?"Correlation  "+(s.correlation===null?"—":s.correlation.toFixed(3))+"   ·   Mid  "+fixed(s.mid_db)+"   ·   Side  "+fixed(s.side_db):"Mono   ·   "+number(channels[0].crossings)+" zero crossings")
}

function packetPanel(n){
    if(n===index) return
    index=n
    const info=byId("packetData")
    info.replaceChildren()
    const {packet:p,coding}=packets[n]
    const mode=p.assignment>=8?["Left-side","Side-right","Mid-side"][p.assignment-8]:p.assignment?"Independent":"Mono"
    show("packetCount",number(n+1)+" / "+number(packets.length))
    byId("prev").disabled=n===0
    byId("next").disabled=n===packets.length-1
    const row=element("div","","metrics")
    row.append(element("b",mode),element("span",number(p.count)+" samples"),element("span",number(p.length)+" B"))
    const detail=element("div","","metrics")
    const models=coding.map(c=>c.kind==="lpc"?"LPC "+c.order:c.kind==="fixed"?"Fixed "+c.order:c.kind)
    detail.append(element("span","Predictors"),element("b",models.join(" / ")))
    info.append(row,detail)
    show("packetRange","Samples "+number(p.start)+" – "+number(p.start+p.count-1))
    byId("packetPanel").title="Byte offset "+number(p.offset)
}

function move(next){
    cursor=clamp(Math.round(next),range.start,range.end)
    byId("head").style.left=percent(cursor)
    markChapter(cursor)
    reviewProgress(cursor)
    rehearsalProgress(cursor)
    if(mapVisible) updateReading(cursor)
    show("elapsed",time(cursor-range.start))
    show("position","Sample "+number(cursor))
    timeline.setAttribute("aria-valuenow",cursor)
    if(packets.length){
        let lo=0,hi=packets.length
        while(lo<hi){
            const mid=(lo+hi)>>1
            if(packets[mid].packet.start<=cursor) lo=mid+1
            else hi=mid
        }
        packetPanel(Math.max(0,lo-1))
    }
}

function halt(){
    request++
    if(source){source.onended=null;source.stop();source.disconnect();source=null}
    if(volume){volume.disconnect();volume=null}
    cancelAnimationFrame(raf)
    show("playLabel","Play")
    byId("play").setAttribute("aria-label","Play")
    byId("playIcon").setAttribute("d","M6 3l15 9-15 9z")
}

function tick(){
    if(!source) return
    let pos=initial+(context.currentTime-origin)*rate
    if(loop&&pos>=end) pos=start+(pos-start)%(end-start)
    move(Math.min(end,pos))
    raf=requestAnimationFrame(tick)
}

async function play(){
    byId("mixAudio")?.pause()
    halt()
    const token=request
    try{
        if(!context) context=new AudioContext()
        await context.resume()
        if(!buffer){
            const bytes=Uint8Array.from(atob(data.preview),x=>x.charCodeAt(0))
            buffer=await context.decodeAudioData(bytes.buffer)
        }
        if(request!==token) return
        if(cursor<start||cursor>=end) move(start)
        source=context.createBufferSource()
        source.buffer=buffer
        volume=context.createGain()
        volume.gain.value=Number(byId("volume").value)*auditionGain/100
        if(monitor){
            const split=context.createChannelSplitter(2)
            source.connect(split)
            split.connect(volume,monitor-1)
        }else source.connect(volume)
        volume.connect(context.destination)
        initial=cursor
        origin=context.currentTime
        source.loop=loop
        source.loopStart=(start-range.start)/rate
        source.loopEnd=(end-range.start)/rate
        source.onended=()=>{halt();move(end)}
        if(loop) source.start(0,(cursor-range.start)/rate)
        else source.start(0,(cursor-range.start)/rate,(end-cursor)/rate)
        show("playLabel","Pause")
        byId("play").setAttribute("aria-label","Pause")
        byId("playIcon").setAttribute("d","M5 4h5v16H5zM14 4h5v16h-5z")
        tick()
    }catch(error){halt();describe("Playback unavailable. Save the listening copy to use another player.")}
}

function select(a,b){
    halt()
    start=clamp(Math.round(a),range.start,range.end-1)
    end=clamp(Math.round(b),start+1,range.end)
    byId("start").value=start
    byId("end").value=end
    show("length",time(end-start))
    const selection=byId("selection")
    selection.hidden=start===range.start&&end===range.end
    selection.style.left=percent(start)
    selection.style.width=100*(end-start)/count+"%"
    move(start)
}

function seek(to){
    const wasPlaying=!!source
    if(to<start||to>end) select(range.start,range.end)
    halt()
    move(to)
    if(wasPlaying) play()
}

function jump(delta){
    const n=clamp(index+delta,0,packets.length-1)
    seek(Math.max(range.start,packets[n].packet.start))
}

function events(){
    const list=byId("markerList")
    function marker(label,a,b){
        const button=element("button",label+"  "+number(a))
        button.onclick=()=>select(a,b)
        list.append(button)
    }
    channels.forEach((ch,i)=>marker("Peak "+labels[i],ch.peak_at,Math.min(range.end,ch.peak_at+Math.ceil(rate/3))))
    for(const item of marks.endpoints.slice(0,64)) marker("Endpoint "+labels[item.channel],item.start,item.end)
    for(const item of marks.quiet.slice(0,64)) marker("Quiet",item.start,item.end)
    show("eventSummary","Markers   ·   "+channels.length+" peaks   /   "+marks.endpoints.length+" endpoint runs   /   "+marks.quiet.length+" quiet intervals")
    if(marks.endpoints.length>64||marks.quiet.length>64) list.append(element("span","Showing the first 64 of each kind."))
}

let currentChapter=-1

function markChapter(sample){
    const ix=data.chapters.findIndex(c=>sample>=c.start&&sample<c.end)
    if(currentChapter===ix) return
    const buttons=byId("chapters").children
    if(currentChapter>=0) buttons[currentChapter].removeAttribute("aria-current")
    if(ix>=0) buttons[ix].setAttribute("aria-current","true")
    currentChapter=ix
}

function openChapter(ix){
    const chapter=data.chapters[ix]
    const wasPlaying=!!source
    select(chapter.start,chapter.end)
    const nav=byId("chapters"),button=nav.children[ix]
    nav.scrollLeft+=button.getBoundingClientRect().left-nav.getBoundingClientRect().left-10
    describe("Track "+chapter.number+" · "+chapter.title+(chapter.partial?" · Excerpt":""))
    if(wasPlaying) play()
}

function stepChapter(direction){
    const chapters=data.chapters
    let at=currentChapter+direction
    if(currentChapter<0){
        at=chapters.findIndex(c=>c.start>cursor)
        if(at<0) at=chapters.length
        if(direction<0) at--
    }
    openChapter(clamp(at,0,chapters.length-1))
}

function setupChapters(){
    if(!data.chapters.length) return
    for(const id of ["chapters","trackKey","trackHelp"]) byId(id).hidden=false
    data.chapters.forEach((c,i)=>{
        const btn=element("button","")
        btn.append(element("b",String(c.number).padStart(2,"0")),c.title,element("span",time(c.end-c.start)+(c.partial?" · excerpt":"")))
        btn.onclick=()=>openChapter(i)
        byId("chapters").append(btn)
    })
}

function setup(){
    document.title=title+" • Groove"
    show("title",title)
    const layout=stereo?(labels[0]==="L"?"Stereo":"Channels "+pair.join(" + ")):"Mono"
    show("format",data.format+"   /   "+(rate/1000)+" kHz   /   "+bits+" bit   /   "+layout)
    show("duration",time(count))
    byId("download").href="data:audio/wav;base64,"+data.preview
    timeline.setAttribute("aria-valuemin",range.start)
    timeline.setAttribute("aria-valuemax",range.end)
    for(const id of ["start","end"]){
        byId(id).min=range.start+(id==="end"?1:0)
        byId(id).max=range.end-(id==="start"?1:0)
        listen(id,"change",()=>{
            const a=byId("start").valueAsNumber,b=byId("end").valueAsNumber
            if(Number.isInteger(a)&&Number.isInteger(b)&&a>=range.start&&a<b&&b<=range.end) select(a,b)
            else {select(start,end);describe("Choose a start before the end, within the recording.")}
        })
    }
    byId("stereo").parentElement.hidden=!stereo
    show("soloA",labels[0])
    if(stereo) show("soloB",labels[1])
    for(const [n,id] of ["stereo","soloA","soloB"].entries()){
        listen(id,"click",()=>{
            monitor=n
            for(const button of byId(id).parentElement.children) button.setAttribute("aria-pressed",button.id===id)
            if(source) play()
        })
    }
    if(!packets.length){
        show("packetLabel","Source")
        for(const id of ["prev","next","frameSelect"]) byId(id).hidden=true
        show("packetData","Integer PCM · "+number(count)+" samples per channel")
        show("packetRange","Samples "+number(range.start)+" – "+number(range.end-1))
    }
    listen("play","click",()=>source?halt():play())
    listen("restart","click",()=>seek(start))
    listen("volume","input",()=>{if(volume) volume.gain.value=Number(byId("volume").value)*auditionGain/100})
    listen("loop","click",()=>{
        loop=!loop
        byId("loop").setAttribute("aria-pressed",loop)
        if(source) play()
    })
    listen("prev","click",()=>jump(-1))
    listen("next","click",()=>jump(1))
    listen("frameSelect","click",()=>{
        const p=packets[index].packet
        select(Math.max(range.start,p.start),Math.min(range.end,p.start+p.count))
    })
    listen("all","click",()=>select(range.start,range.end))
    listen("shortcuts","click",()=>byId("help").showModal())
    listen("copy","click",async()=>{
        const text=start+" "+end
        try{await navigator.clipboard.writeText(text);describe("Copied range  "+text)}
        catch{describe("Range to copy  "+text)}
    })
    let drag
    const at=e=>clamp(Math.round(range.start+(e.clientX-timeline.getBoundingClientRect().left)*count/timeline.clientWidth),range.start,range.end)
    timeline.onpointerdown=e=>{
        if(e.button!==0) return
        timeline.setPointerCapture(e.pointerId)
        drag={base:at(e),x:e.clientX,active:false}
    }
    timeline.onpointermove=e=>{
        if(!drag) return
        if(Math.abs(e.clientX-drag.x)>3) drag.active=true
        if(drag.active) select(Math.min(drag.base,at(e)),Math.max(drag.base,at(e)))
    }
    timeline.onpointerup=e=>{
        if(drag&&!drag.active) seek(at(e))
        drag=null
    }
    timeline.onpointercancel=()=>{drag=null}
    timeline.addEventListener("pointermove",e=>{
        if(!drag) timeline.title="Sample "+number(at(e))+" · "+time(at(e)-range.start)
    })
    document.addEventListener("keydown",event=>{
        if(event.metaKey||event.ctrlKey||event.altKey||byId("help").open||!(event.target instanceof Element)||event.target.matches("input,select")) return
        const k=event.key.toLowerCase()
        if(k===" "&&event.target.matches("button,summary,a")) return
        if(k===" ") byId("play").click()
        else if(k==="l") byId("loop").click()
        else if((k===","||k===".")&&data.chapters.length) stepChapter(k===","?-1:1)
        else if(k==="v"&&mapData) toggleView(!mapVisible)
        else if(k==="home") seek(start)
        else if(k==="a") byId("all").click()
        else if(k==="[") select(cursor,end)
        else if(k==="]") select(start,cursor)
        else if(k==="arrowleft"||k==="arrowright") seek(cursor+(event.shiftKey?1:Math.round(rate*.1))*(k==="arrowleft"?-1:1))
        else return
        event.preventDefault()
    })
    setupChapters()
    initializeMap()
    sleeve()
    draw()
    levelsPanel()
    events()
    select(start,end)
    new ResizeObserver(draw).observe(timeline)
}

const mapData=data.spectrum
let mapVisible=!!mapData,logarithmic=true,reading=-1,mapPixels,mapLayout
const tones=[[15,21,29],[25,32,55],[42,47,85],[91,66,113],[165,80,110],[242,120,88],[255,198,115],[255,251,203]]
const signed=value=>(value>0?"+":"")+value.toFixed(1)
const binName=hz=>hz>=1000?(hz/1000).toFixed(2)+" kHz":hz.toFixed(1)+" Hz"

function colorTable(){
    const floor=Number(byId("floor").value)
    const table=[]
    for(let i=0;i<256;i++){
        const pos=clamp(1+(i-240)/(2*floor),0,1)*(tones.length-1)
        const k=Math.floor(pos),mix=pos-k
        const a=tones[k],b=tones[Math.min(k+1,tones.length-1)]
        table.push(a.map((x,j)=>Math.round(x+(b[j]-x)*mix)))
    }
    return table
}

function nearestColumn(sample){
    const {grid,columns}=mapData
    let lo=0,hi=columns.length-1
    while(lo<hi){
        const mid=(lo+hi)>>1
        const border=Math.floor((columns[mid].center+columns[mid+1].center)/2)
        if(sample<border) hi=mid
        else lo=mid+1
    }
    const start=columns[lo].center-Math.floor(grid.length/2)
    if(sample<start||sample>=start+grid.length&&sample!==range.end) return -1
    return lo
}

function renderMap(ctx,w,top,bottom){
    const {columns,grid,step}=mapData
    const rows=grid.size/2+1,height=bottom-top
    const axis=t=>logarithmic?(rows-1)**t:t*(rows-1)
    const yFor=bin=>bottom-height*(logarithmic?Math.log(bin)/Math.log(rows-1):bin/(rows-1))
    mapLayout={top,bottom,axis,rows}
    const palette=colorTable()
    const plot=document.createElement("canvas")
    plot.width=columns.length
    plot.height=height
    const layer=plot.getContext("2d"),im=layer.createImageData(columns.length,height)
    for(let y=0;y<height;y++){
        const low=Math.round(axis(1-(y+1)/height)),high=Math.round(axis(1-y/height))
        for(let x=0;x<columns.length;x++){
            let intensity=0
            for(let k=low;k<=high;k++) intensity=Math.max(intensity,mapPixels[x*rows+k])
            const [r,g,b]=palette[intensity]
            const at=(y*columns.length+x)*4
            im.data[at]=r
            im.data[at+1]=g
            im.data[at+2]=b
            im.data[at+3]=255
        }
    }
    layer.putImageData(im,0,0)
    ctx.imageSmoothingEnabled=false
    const horizontal=n=>(n-range.start)*w/count
    columns.forEach((col,i)=>{
        const left=Math.max(col.center-Math.floor(grid.length/2),i?0.5*(col.center+columns[i-1].center):range.start)
        const right=Math.min(col.center+Math.ceil(grid.length/2),i+1<columns.length?0.5*(col.center+columns[i+1].center):range.end)
        const a=Math.floor(horizontal(left)),b=Math.ceil(horizontal(right))
        ctx.drawImage(plot,i,0,1,height,a,top,Math.max(1,b-a),height)
    })
    ctx.imageSmoothingEnabled=true
    ctx.textAlign="left"
    for(let i=1;i<=5;i++){
        const y=bottom-i*height/5
        ctx.fillStyle="#ede7ff25"
        ctx.fillRect(0,y,w,1)
        const label=binName(axis(i/5)*step)
        ctx.fillStyle="#101620cf"
        ctx.fillRect(0,y,ctx.measureText(label).width+10,17)
        ctx.fillStyle="#ecedf4"
        ctx.fillText(label,5,y+12)
    }
    ctx.lineWidth=2
    ctx.strokeStyle="#c6ffdd"
    ctx.beginPath()
    let last=false
    for(const column of columns){
        const bin=column.tone?.hz/step
        if(!bin||bin<axis(0)){last=false;continue}
        const x=horizontal(column.center),y=yFor(bin)
        if(last) ctx.lineTo(x,y)
        else ctx.moveTo(x,y)
        last=true
    }
    ctx.stroke()
}

function updateReading(at){
    const ix=nearestColumn(at)
    if(ix===reading) return
    reading=ix
    const col=mapData.columns[ix]
    if(col) byId("slice").title="Centered at sample "+number(col.center)
    byId("slice").disabled=!col
    const peaks=byId("peaks")
    peaks.replaceChildren()
    if(col?.peaks.length){
        for(const p of col.peaks){
            const item=element("span","")
            item.append(element("b",p.note.name)," "+binName(p.hz))
            item.title=fixed(p.db)+" dBFS · "+signed(p.note.cents)+" cents"
            peaks.append(item)
        }
    }else peaks.textContent=col?"No spectral peaks":"Between sampled windows"
    if(!options.map.tune) return
    const p=col?.tone
    show("tone",p?.note?p.note.name+"   "+signed(p.note.cents)+" cents · "+(100*p.clarity).toFixed(0)+"% clarity":p?.reason||"")
    const buttons=byId("line").children
    for(const [i,n] of mapData.notes.entries()){
        const active=!!col&&col.center>=n.start&&col.center<n.end
        if(buttons[i].getAttribute("aria-current")!==String(active)) buttons[i].setAttribute("aria-current",String(active))
    }
}

function toggleView(enabled){
    mapVisible=enabled
    byId("waveView").setAttribute("aria-pressed",!enabled)
    byId("mapView").setAttribute("aria-pressed",enabled)
    for(const id of ["scaleTools","contrast","reading"]) byId(id).hidden=!enabled
    byId("notes").hidden=!enabled||!options.map.tune
    show("mapSource",enabled?(options.map.channel.match(/^\d+$/)?"Channel ":"")+options.map.channel+" · "+fixed(mapData.step)+" Hz/bin":"")
    describe(enabled?"Point at the spectrum to inspect a bin. Drag to select.":"Drag across the waveform to select a passage.")
    show("probe","")
    reading=-2
    if(enabled) updateReading(cursor)
    draw()
}

function initializeMap(){
    show("mapRef","A4 · "+options.map.reference+" Hz")
    if(!mapData) return
    mapPixels=Uint8Array.from(atob(mapData.pixels),s=>s.charCodeAt(0))
    for(const id of ["viewTools","viewKey","viewHelp"]) byId(id).hidden=false
    listen("waveView","click",()=>toggleView(false))
    listen("mapView","click",()=>toggleView(true))
    for(const id of ["linearView","logView"]){
        listen(id,"click",()=>{
            logarithmic=id==="logView"
            byId("linearView").setAttribute("aria-pressed",!logarithmic)
            byId("logView").setAttribute("aria-pressed",logarithmic)
            draw()
        })
    }
    listen("floor","input",()=>{
        show("floorValue","−"+byId("floor").value+" dB")
        draw()
    })
    listen("slice","click",()=>{
        const a=mapData.columns[reading].center-Math.floor(mapData.grid.length/2)
        select(a,a+mapData.grid.length)
    })
    for(const n of mapData.notes){
        const btn=element("button","")
        btn.append(element("b",n.name),signed(n.cents)+"¢",element("small",time(n.start-range.start)))
        btn.title="Spread "+fixed(n.spread)+" cents · "+number(n.end-n.start)+" samples"
        btn.onclick=()=>select(n.start,n.end)
        byId("line").append(btn)
    }
    if(!mapData.notes.length) show("line","No sustained notes in this passage.")
    listen("timeline","pointermove",e=>{
        if(!mapVisible) return
        const rect=timeline.getBoundingClientRect()
        const {top,bottom,axis,rows}=mapLayout
        const col=nearestColumn(range.start+count*(e.clientX-rect.left)/rect.width)
        const ratio=(bottom-e.clientY+rect.top)/(bottom-top)
        if(col<0||ratio<0||ratio>1) return show("probe","")
        const bin=Math.round(axis(ratio)),value=mapPixels[col*rows+bin]
        show("probe",binName(bin*mapData.step)+" · "+(value===0?"≤−120":(value/2-120).toFixed(1))+" dBFS")
    })
    listen("timeline","pointerleave",()=>show("probe",""))
    toggleView(true)
}
setup()
