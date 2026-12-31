const { chromium }=require('playwright')
const assert=require('node:assert/strict')
require('node:fs').mkdirSync('build', {recursive:true})
const url=require('node:url').pathToFileURL(process.cwd()+'/Nissen.html').href
;(async()=>{
const browser=await chromium.launch()
try{
const page=await browser.newPage({viewport:{width:1280,height:850}})
const errors=[]
page.on('pageerror',e=>errors.push(String(e)))
await page.goto(url)
assert.deepEqual(errors,[])
const {spawn}=require('node:child_process')
const {once}=require('node:events')
await page.setViewportSize({width:1280,height:720})
await page.addStyleTag({content:`
section{margin:0;width:1280px;max-width:none;height:720px;border:none;padding:18px 36px}
#lab .switch,.controls,.jump,.note,footer,section:not(:first-of-type) {display:none}
body[data-plate] #lab{display:none}body[data-plate] section:nth-of-type(2){display:block!important}
section:nth-of-type(2) .cols{display:none}
#lab .description{flex:1}
section header{margin:10px 0 15px}h1,h2{font-size:36px}
#stripe{font-size:20px;font-weight:520;position:fixed;bottom:0;left:0;right:0;height:76px;display:flex;align-items:center;background:#112d40;color:white;padding:0 36px}
#stripe b{color:#f2bb63; margin-right:19px;letter-spacing:1px;font-size:15px}
section:nth-of-type(2) .plate{margin-top:12px} section:nth-of-type(2)>p{max-width:none}
#insight{font-size:16px}
`})
await page.evaluate(()=>document.body.insertAdjacentHTML('beforeend','<div id="stripe"></div>'))
const seq=[
['plate',0,3.9,'THE RETROFIT','A travelling picker moves the needles. A separate servo turns the crank.'],
['heel',0,2.5,'01   HEEL','Hold the rear loops. Only the front half will knit back and forth.'],
['heel',1,2.5,'02   NARROW','Lift one edge needle. Retract the tool before the carrier moves.'],
['heel',2,2.5,'02   NARROW','Switch sides after each pass. The centre gets more rows than the edges.'],
['heel',28,2.4,'03   TURN','After alternating inward, just 14 needles remain in work.'],
['heel',29,2.8,'04   WIDEN','Lower one needle, check its latch and clear the picker.'],
['heel',30,2.1,'04   WIDEN','Repeat on the opposite side until the corner join.'],
['heel',54,2.7,'05   HAND BACK','Hold the outer pair for a manual join and restore the instep ribbing.'],
['toe',0,2.6,'06   TOE','Start on a plain round. Move the rib stitches to the cylinder first.'],
['toe',26,2.7,'07   TURN','Stop one needle earlier on each side. This leaves 16 in work.'],
['toe',27,4.7,'08   TWO PICKS','At the same stop, return slot 13 and then slot 30. Only then traverse.'],
['toe',28,2.4,'09   WIDEN','Continue with single returns on alternate sides.'],
['toe',50,3.7,'10   FINISH','The operator restores the held loops, knits the exit and grafts the toe.']
]
const fps=24, encoder=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate',String(fps),'-vcodec','png','-i','-','-an','-c:v','libx264','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart','build/Nissen.mp4'],{stdio:['pipe','inherit','inherit']})
const completed=once(encoder,'close')
for(const [part,num,duration,tag,txt] of seq){
 await page.evaluate(({part,tag,txt})=>{
 document.body.toggleAttribute('data-plate',part==='plate')
 document.getElementById('stripe').innerHTML='<b>'+tag+'</b>'+txt
 },{part,tag,txt})
 let cached,old
 const count=Math.round(duration*fps)
 for(let j=0;j<count;j++){
 const f=num===0?1:Math.max(0,Math.min(1,(j/count-.06)*1.27))
 if(f!==old){
 if(part!=='plate')await page.evaluate(([m,i,v])=>show(m,i,v),[part,num,f])
 cached=await page.screenshot()
 old=f
 }
 if(!encoder.stdin.write(cached))await once(encoder.stdin,'drain')
 }
}
encoder.stdin.end()
assert.equal((await completed)[0],0)
assert.deepEqual(errors,[])
}finally{await browser.close()}
})()
