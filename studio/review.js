function initializeReview(review){
    const {bars,peaks,integrated,span,events,proposals,cues}=review
    const db=x=>x==null?"—":x.toFixed(2)
    const metric=(name,value,unit)=>{
        const card=element("div",""),reading=element("strong",db(value))
        reading.append(element("small",unit))
        card.append(element("span",name),reading)
        byId("loudCards").append(card)
    }
    const peak=peaks.max_gain_db===null?null:peaks.ceiling-peaks.max_gain_db
    metric("Integrated",integrated.lufs,"LUFS")
    metric("Range",span?.lu,"LU")
    metric("Peak · 4× + PCM",peak,"dBFS")
    metric("Headroom",peaks.max_gain_db,"dB")
    show("reviewSource",peaks.planes.length+" ch · ceiling "+db(peaks.ceiling)+" dBFS")
    byId("historyDownload").href=URL.createObjectURL(new Blob([review.csv],{type:"text/csv"}))
    for(const [i,c] of cues.entries()){
        const chip=byId("chapters").children[i]
        chip.querySelector("span").append(" · "+db(c.level)+" LUFS")
        chip.title="Sample peak "+db(c.sample_peak)+" dBFS"
    }
    for(const item of events){
        const button=element("button",item.label)
        button.append(element("small",item.detail+" · "+time(item.at-range.start)))
        button.dataset.kind=item.kind
        button.onclick=()=>{
            select(item.range.start,item.range.end)
            describe(item.label+" at sample "+number(item.at)+" · "+item.detail)
        }
        byId("reviewMarks").append(button)
    }
    byId("history").hidden=!bars.length
    if(bars.length) initializeHistory(bars)
    byId("audition").hidden=!proposals.length
    if(proposals.length) initializeGain(proposals)
}

function initializeGain(proposals){
    const input=byId("target")
    for(const [i,p] of proposals.entries()){
        const option=element("option",p.target+" LUFS")
        option.value=i
        option.selected=p.target===-16
        input.append(option)
    }
    let enabled=false
    const change=on=>{
        enabled=on
        const plan=proposals[Number(input.value)]
        auditionGain=enabled?plan.multiplier:1
        if(volume) volume.gain.setTargetAtTime(Number(byId("volume").value)*auditionGain/100,context.currentTime,.015)
        byId("original").setAttribute("aria-pressed",!enabled)
        byId("preview").setAttribute("aria-pressed",enabled)
        const gain=(plan.db>0?"+":"")+plan.db.toFixed(2)
        show("applied",gain+" dB → "+plan.estimate.toFixed(2)+" LUFS"+(plan.limited?" · peak limited":"")+(enabled?" · listening only":""))
    }
    listen("target","change",()=>change(enabled))
    listen("original","click",()=>change(false))
    listen("preview","click",()=>change(true))
    change(false)
}

function initializeHistory(bars){
    const slider=byId("historySlider")
    const canvas=byId("historyChart")
    slider.max=bars.length-1
    let inspected=-1
    function inspect(idx){
        if(inspected===idx) return
        inspected=idx
        slider.value=idx
        const row=bars[idx]
        const when=time(row.moment.end-range.start)
        const read="M "+fixed(row.momentary)+" · S "+(row.short?fixed(row.short_term):"—")+" LUFS"
        show("historyTime",when)
        show("historyReading",read)
        byId("pickShort").disabled=!row.short
        byId("historyCursor").style.left=100*(idx+.5)/bars.length+"%"
        slider.setAttribute("aria-valuetext",when+" · "+read)
    }
    function choose(span){
        select(span.start,span.end)
        describe("Selected "+number(span.end-span.start)+" samples from "+number(span.start))
    }
    listen("historySlider","input",()=>inspect(slider.valueAsNumber))
    listen("pickMoment","click",()=>choose(bars[inspected].moment))
    listen("pickShort","click",()=>choose(bars[inspected].short))
    reviewProgress=at=>{
        if(!source||slider.matches(":active")) return
        let lo=0,hi=bars.length-1
        while(lo<hi){
            const mid=(lo+hi)>>1
            if(bars[mid].moment.end<at) lo=mid+1
            else hi=mid
        }
        inspect(lo)
    }
    function paint(){
        const w=canvas.clientWidth,h=canvas.clientHeight,r=devicePixelRatio||1
        if(w<=33||h===0) return
        canvas.width=w*r
        canvas.height=h*r
        const ctx=canvas.getContext("2d")
        ctx.scale(r,r)
        const top=Math.max(0,Math.ceil(Math.max(...bars.map(b=>b.momentary??-90))/12)*12)
        const low=Math.max(-72,Math.min(-36,Math.floor(Math.min(...bars.map(b=>b.retained?b.momentary:0))/12)*12))
        const y=value=>7+(h-14)*(top-clamp(value??low,low,top))/(top-low)
        const step=(w-33)/bars.length
        ctx.fillStyle="#91a4a0"
        ctx.font="10px monospace"
        for(let level=low;level<=top;level+=12){
            ctx.fillText(level,0,y(level)+3)
            ctx.fillStyle="#2a373a"
            ctx.fillRect(33,y(level),w-33,1)
            ctx.fillStyle="#91a4a0"
        }
        bars.forEach((b,i)=>{
            ctx.fillStyle=b.retained?"#65bea4":"#485e5c"
            ctx.fillRect(33+i*step,y(b.momentary),Math.max(1,step-.8),Math.max(1,y(low)-y(b.momentary)))
        })
        ctx.strokeStyle="#ffb16e"
        ctx.lineWidth=2
        ctx.beginPath()
        let active=false
        bars.forEach((b,i)=>{
            if(b.short_term===null){active=false;return}
            const x=33+(i+.5)*step
            if(active) ctx.lineTo(x,y(b.short_term))
            else ctx.moveTo(x,y(b.short_term))
            active=true
        })
        ctx.stroke()
    }
    inspect(0)
    paint()
    new ResizeObserver(paint).observe(canvas)
}

initializeReview(data.review)
