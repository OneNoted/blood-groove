function createMontageEngine(project,preview){
    const unpack=value=>Uint8Array.from(atob(value),c=>c.charCodeAt(0))
    const module=new WebAssembly.Module(unpack(project.wasm))
    const w=new WebAssembly.Instance(module).exports
    const reserve=n=>w.blood_alloc(n,8)
    const source=unpack(preview),channels=source[22]
    const {rate,samples,region}=project.edit
    const input=reserve(source.length-44),values=(source.length-44)/2
    const output=reserve(4000000*2*channels)
    const columns=1440,peaks=reserve(columns*4)
    const words=reserve(256*56),offsets=reserve(257*8)
    const scratch=reserve(256*56),positions=reserve(257*8)
    const bytes=(p,n)=>new Uint8Array(w.memory.buffer,p,n)
    const wide=(p,n)=>new BigUint64Array(w.memory.buffer,p,n)
    bytes(input,source.length-44).set(source.subarray(44))
    let length=0,clips=0
    const invalid=message=>{throw new Error(message)}
    const reasons=[
        "", "Choose a range inside the source.", "Use a gain from 0 to 1000.",
        "Shorten the fades to fit.", "Shorten the overlap or use zero on the first clip.",
        "The mix exceeds four million samples.", "Invalid clip list."
    ]
    const integer=x=>{
        if(!Number.isSafeInteger(x)||x<0) invalid("Sample positions and gains must be nonnegative integers.")
        return x
    }
    function normalize(item){
        if(!item||typeof item!=="object") invalid("Missing clip.")
        const {start,end,join=0,gain=1000,fade_in=0,fade_out=0,reverse=false}=item
        if(typeof reverse!=="boolean") invalid("Reverse must be true or false.")
        return {start:integer(start),end:integer(end),join:integer(join),gain:integer(gain),
                fade_in:integer(fade_in),fade_out:integer(fade_out),reverse}
    }
    function prepare(edit){
        if(edit?.version!==1||edit.rate!==rate||edit.samples!==samples) invalid("This list has a different version, sample rate or length.")
        if(edit.region?.start!==region.start||edit.region.end!==region.end) invalid("Open this list with the matching source region.")
        const {title,cuts}=edit
        if(typeof title!=="string"||!title.trim()||/[\x00-\x1f\x7f]/.test(title)||new TextEncoder().encode(title).length>240)
            invalid("Choose a single-line title of 1 to 240 bytes.")
        if(!Array.isArray(cuts)||!cuts.length||cuts.length>256) invalid("Use between 1 and 256 clips.")
        const list=cuts.map(normalize)
        const packed=wide(scratch,list.length*7)
        list.forEach((c,i)=>packed.set([c.start,c.end,c.join,c.gain,c.fade_in,c.fade_out,+c.reverse].map(BigInt),7*i))
        const issue=w.arrange(scratch,packed.length,BigInt(region.start),BigInt(region.end),positions,list.length+1)
        if(issue) invalid("Clip "+(1+Math.floor(issue/100))+" · "+reasons[issue%100])
        return {version:1,title,rate,samples,region:{...region},cuts:list}
    }
    function render(edit){
        const clean=prepare(edit)
        clips=clean.cuts.length
        wide(words,clips*7).set(wide(scratch,clips*7))
        wide(offsets,clips+1).set(wide(positions,clips+1))
        const clock=Array.from(wide(offsets,clips+1),Number)
        length=clock[clips]
        const size=length*channels
        if(w.render(words,clips*7,BigInt(region.start),channels,input,values,output,size)!==length)
            invalid("Could not render the mix.")
        if(w.extrema(output,size,channels,peaks,columns*2)!==columns) invalid("Could not draw the waveform.")
        const header=source.slice(0,44),fields=new DataView(header.buffer)
        fields.setUint32(4,size*2+36,true)
        fields.setUint32(40,size*2,true)
        const audio=new Blob([header,bytes(output,size*2)],{type:"audio/wav"})
        return {edit:clean,clock,length,audio,peaks:new Int16Array(w.memory.buffer,peaks,columns*2)}
    }
    function trace(sample){
        const index=w.clip(offsets,clips+1,sample)
        return index>=clips?null:{index,sample:Number(w.origin(words,clips*7,offsets,clips+1,sample))}
    }
    function quiet(target,first,last,trailing){
        const p=w.quiet(input,values,channels,target-region.start,first-region.start,last-region.start,+trailing)
        if(p===4294967295) invalid("Select a range inside the source.")
        return region.start+p
    }
    function slice(left,right){
        integer(left)
        integer(right)
        if(left>right||right>length) invalid("Choose a sample inside the mix.")
        const count=w.slice(words,clips*7,BigInt(region.start),BigInt(region.end),left,right,scratch,256*7)
        if(!count) invalid("Choose an interior point outside fades and overlaps. Use at most 256 clips.")
        return Array.from({length:count},(_,i)=>{
            const [start,end,join,gain,fade_in,fade_out,direction]=Array.from(wide(scratch+i*56,7),Number)
            return {start,end,join,gain,fade_in,fade_out,reverse:!!direction}
        })
    }
    return {render,trace,quiet,slice}
}
