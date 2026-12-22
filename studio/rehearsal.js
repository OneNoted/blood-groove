function initializeRehearsal({bpm,slot,report}){
    const {results,measured,centered,reference,tolerance}=report
    const lane=byId("passages")
    const field=v=>v==null?"":v
    const missing=v=>v==null?"—":Math.abs(v)<.05?"0.0¢":signed(v)+"¢"
    let current=-1
    const csv=["line,note,start,end,target_hz,cents,spread_cents,beats_hz,verdict,center_hz,h1_db,h2_db,h3_db,h4_db,h5_db,h6_db,h7_db,h8_db"]
    function harmonics(profile){
        const row=byId("harmonicBars")
        row.replaceChildren()
        show("fundamental",profile?fixed(profile.fundamental)+" Hz":"")
        show("harmonicRead","")
        if(!profile) return show("harmonicBars","Insufficient stable cycles.")
        for(const [i,band] of profile.bands.entries()){
            const button=element("button",""),bar=element("i","")
            const level=band.relative===null?"< −120":fixed(band.relative)
            button.title="H"+(i+1)+" · "+fixed(band.hz)+" Hz · "+level+" dB"
            button.setAttribute("aria-label",button.title)
            bar.style.setProperty("--level",clamp(100+(band.relative??-120)/.6,0,100)+"%")
            button.append(bar,element("span","H"+(i+1)))
            button.onclick=()=>{
                for(const child of row.children) child.setAttribute("aria-pressed",child===button)
                show("harmonicRead",button.title)
            }
            row.append(button)
        }
        row.children[profile.dominant-1].click()
    }
    function focusNote(i){
        if(i===current) return
        current=i
        const {target,verdict,cents,beats,profile}=results[i]
        show("pitchName",target.name)
        show("pitchVerdict",verdict+"  "+missing(cents))
        byId("pitchVerdict").dataset.flag=String(verdict!=="centered")
        show("targetLine","Line "+target.line)
        show("pitchTarget","Target "+fixed(target.hz)+" Hz")
        show("pitchBeats",beats===null?"":"Beat "+fixed(beats)+" Hz")
        const pin=byId("pitchPin")
        pin.hidden=cents===null
        pin.style.left=clamp(50+cents/2,0,100)+"%"
        harmonics(profile)
        for(const [n,b] of Array.from(lane.children).entries()) b.setAttribute("aria-current",n===i)
        const button=lane.children[i]
        if(button.offsetLeft<lane.scrollLeft||button.offsetLeft+button.offsetWidth>lane.scrollLeft+lane.clientWidth)
            lane.scrollLeft=button.offsetLeft-lane.clientWidth/3
    }
    function choose(i){
        byId("mixAudio")?.pause()
        const {target}=results[i]
        select(target.start,target.end)
        focusNote(i)
    }
    function audition(id){
        choose(current)
        byId(id).click()
        if(!loop) byId("loop").click()
        play()
    }
    for(const [i,item] of results.entries()){
        const {target,profile,verdict,cents,span,beats}=item
        const button=element("button","")
        button.dataset.flag=String(verdict!=="centered")
        button.append(element("b",target.name),element("span",missing(cents)))
        button.title="Line "+target.line+" · "+verdict+" · "+time(target.start-range.start)
        button.onclick=()=>choose(i)
        lane.append(button)
        const bands=Array.from({length:8},(_,n)=>field(profile?.bands[n]?.relative))
        csv.push([target.line,target.name,target.start,target.end,target.hz,field(cents),field(span),field(beats),verdict,field(profile?.fundamental),...bands].join(","))
    }
    byId("performanceCSV").href=URL.createObjectURL(new Blob([csv.join("\r\n")+"\r\n"],{type:"text/csv"}))
    byId("passBand").style.left=50-tolerance/2+"%"
    byId("passBand").style.width=tolerance+"%"
    show("grade",centered+" / "+results.length+" centered · ±"+tolerance+"¢")
    show("takeInfo",measured+" measured · Ch "+report.channel+" · "+bpm+" BPM · A4 "+reference+" Hz")
    byId("loopOther").hidden=byId("loopBoth").hidden=!stereo
    if(stereo) show("loopOther","Loop "+labels[1-slot])
    listen("loopTake","click",()=>audition(stereo?(slot?"soloB":"soloA"):"stereo"))
    listen("loopOther","click",()=>audition(slot?"soloA":"soloB"))
    listen("loopBoth","click",()=>audition("stereo"))
    listen("stopLoop","click",()=>{
        halt()
        if(loop) byId("loop").click()
    })
    byId("flagNext").disabled=results.length===centered
    listen("flagNext","click",()=>{
        for(let offset=1;offset<=results.length;offset++){
            const i=(current+offset)%results.length
            if(results[i].verdict!=="centered") return choose(i)
        }
    })
    rehearsalProgress=position=>{
        const i=results.findIndex(({target})=>target.start<=position&&target.end>position)
        if(i>=0) focusNote(i)
    }
    focusNote(0)
}

initializeRehearsal(data.rehearsal)
