function createMontageEngine(project,preview){
    const unpack=value=>Uint8Array.from(atob(value),c=>c.charCodeAt(0))
    const wasm=new WebAssembly.Instance(new WebAssembly.Module(unpack(project.wasm))).exports
    wasm.__wasm_call_ctors?.()
    const none=0xffffffff,cutBytes=56,mostCuts=256,mostOutput=4000000,columns=1440
    const wave=unpack(preview),channels=wave[22]
    const {rate,samples,region}=project.edit
    const reserve=n=>wasm.blood_alloc(n,8)>>>0
    const input=reserve(wave.length-44),values=(wave.length-44)/2
    const output=reserve(mostOutput*channels*2)
    const peaks=reserve(columns*4),words=reserve(240)
    const placed={cuts:reserve(mostCuts*cutBytes),offsets:reserve((mostCuts+1)*8)}
    const draft={cuts:reserve(mostCuts*cutBytes),offsets:reserve((mostCuts+1)*8)}
    const bytes=(p,n)=>new Uint8Array(wasm.memory.buffer,p,n)
    const wide=(p,n)=>new BigUint64Array(wasm.memory.buffer,p,n)
    bytes(input,wave.length-44).set(wave.subarray(44))
    let length=0,clips=0,list=[],clock=[]
    const invalid=message=>{throw new Error(message)}
    const whole=x=>{
        if(!Number.isSafeInteger(x)||x<0) invalid("Sample positions and gains must be nonnegative integers.")
        return x
    }
    const explain=code=>new TextDecoder().decode(bytes(words,wasm.mixer_explain(code,words,240)>>>0).slice())
    function normalize(item){
        if(!item||typeof item!=="object") invalid("Missing clip.")
        const {start,end,join=0,gain=1000,fade_in=0,fade_out=0,reverse=false}=item
        if(typeof reverse!=="boolean") invalid("Reverse must be true or false.")
        return {start:whole(start),end:whole(end),join:whole(join),gain:whole(gain),
                fade_in:whole(fade_in),fade_out:whole(fade_out),reverse}
    }
    const writeCuts=(at,cuts)=>cuts.forEach((c,i)=>
        wide(at+i*cutBytes,7).set([c.start,c.end,c.join,c.gain,c.fade_in,c.fade_out,+c.reverse].map(BigInt)))
    const readCuts=(at,count)=>Array.from({length:count},(_,i)=>{
        const [start,end,join,gain,fade_in,fade_out]=Array.from(wide(at+i*cutBytes,6),Number)
        return {start,end,join,gain,fade_in,fade_out,reverse:bytes(at+i*cutBytes+48,1)[0]===1}
    })
    function prepare(edit){
        if(edit?.version!==1||edit.rate!==rate||edit.samples!==samples) invalid("This list has a different version, sample rate or length.")
        if(edit.region?.start!==region.start||edit.region.end!==region.end) invalid("Open this list with the matching source region.")
        const {title,cuts}=edit
        if(typeof title!=="string"||!title.trim()||/[\x00-\x1f\x7f]/.test(title)||new TextEncoder().encode(title).length>240)
            invalid("Choose a single-line title of 1 to 240 bytes.")
        if(!Array.isArray(cuts)||!cuts.length||cuts.length>mostCuts) invalid("Use between 1 and "+mostCuts+" clips.")
        const clean=cuts.map(normalize)
        writeCuts(draft.cuts,clean)
        const code=wasm.mixer_place(draft.cuts,clean.length,BigInt(region.start),BigInt(region.end-region.start),draft.offsets,clean.length+1)>>>0
        if(code===none) invalid("Invalid clip list.")
        if(code) invalid("Clip "+(1+Math.floor(code/256))+" · "+explain(code))
        return {version:1,title,rate,samples,region:{...region},cuts:clean}
    }
    function render(edit){
        const clean=prepare(edit),count=clean.cuts.length
        bytes(placed.cuts,count*cutBytes).set(bytes(draft.cuts,count*cutBytes))
        wide(placed.offsets,count+1).set(wide(draft.offsets,count+1))
        clips=count
        list=clean.cuts
        clock=Array.from(wide(placed.offsets,count+1),Number)
        length=clock[count]
        const size=length*channels
        if(!wasm.mixer_render(placed.cuts,count,placed.offsets,count+1,BigInt(region.start),input,values,channels,output,size))
            invalid("Could not render the mix.")
        if(!wasm.mixer_extremes(output,size,channels,peaks,columns*2)) invalid("Could not draw the waveform.")
        const header=wave.slice(0,44),fields=new DataView(header.buffer)
        fields.setUint32(4,size*2+36,true)
        fields.setUint32(40,size*2,true)
        const audio=new Blob([header,bytes(output,size*2)],{type:"audio/wav"})
        return {edit:clean,clock,length,audio,peaks:new Int16Array(wasm.memory.buffer,peaks,columns*2)}
    }
    function trace(sample){
        const index=wasm.mixer_clip(placed.offsets,clips+1,BigInt(sample))>>>0
        if(index===none) return null
        const cut=list[index],at=sample-clock[index]
        return {index,sample:cut.reverse?cut.end-1-at:cut.start+at}
    }
    function quiet(target,first,last,trailing){
        const near=[target,first,last].map(x=>BigInt(x-region.start))
        const found=wasm.mixer_quiet(input,values,channels,...near,trailing)>>>0
        if(found===none) invalid("Select a range inside the source.")
        return region.start+found
    }
    function part(from,to){
        if(from===to) return []
        const count=wasm.mixer_slice(placed.cuts,clips,placed.offsets,clips+1,BigInt(from),BigInt(to),draft.cuts,mostCuts)>>>0
        if(count===none) invalid("Choose an interior point outside fades and overlaps.")
        return readCuts(draft.cuts,count)
    }
    function check(sample){
        whole(sample)
        if(sample>length) invalid("Choose a sample inside the mix.")
    }
    function slice(from,to){
        check(from)
        check(to)
        return part(from,to)
    }
    function split(sample){
        check(sample)
        const cuts=[...part(0,sample),...part(sample,length)]
        if(cuts.length>mostCuts) invalid("Use between 1 and "+mostCuts+" clips.")
        return cuts
    }
    return {render,trace,quiet,slice,split}
}
