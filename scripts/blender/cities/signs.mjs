// Billboards, shop signs and the rooms seen through windows, drawn in Chrome. Every brand is invented.
import fs from 'node:fs'
import { chromium } from 'playwright-core'
const root=new URL('../../../public/photos/',import.meta.url).pathname
process.chdir(process.env.CITY_ASSETS);fs.mkdirSync('ads',{recursive:true});fs.mkdirSync('win',{recursive:true})
const u=p=>`data:image/${p.endsWith('webp')?'webp':'jpeg'};base64,`+fs.readFileSync(p).toString('base64')
const P=k=>u(`ads/p_${k}.jpg`),G=k=>u(`${root}${k}.webp`)
const F='https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..900&family=Playfair+Display:ital,wght@0,500;0,800;1,500&family=Bebas+Neue&family=Poppins:wght@400;600;800&family=Jost:wght@400;600&family=Abril+Fatface&family=Noto+Serif+TC:wght@700;900&family=Oswald:wght@500;700&family=Limelight&family=Pacifico&display=swap'
const ads={ // name:[w,h,img,scale,posx,posy,html]
a_watch:[900,1200,P('digital_wrist_watch'),2.1,54,50,`<b style="font:600 70px Jost;letter-spacing:.3em;top:90px;left:0;right:0;text-align:center">HALDEN</b><b style="font:400 44px Jost;bottom:90px;left:0;right:0;text-align:center">On time since the last time.</b>`],
a_boom:[1600,900,P('boombox'),1.25,24,44,`<b style="font:900 190px/.86 Archivo;font-stretch:75%;right:70px;top:120px;text-align:right">PLAY IT<br>OUT LOUD</b><b style="font:800 52px Archivo;right:74px;bottom:90px">rovo audio</b>`],
a_specs:[1600,900,P('round_spectacles'),1.5,50,62,`<b style="font:500 150px Playfair Display;color:#2a1a14;top:70px;left:0;right:0;text-align:center">Ostro Eyewear</b><b style="font:400 42px Jost;color:#2a1a14;bottom:60px;left:0;right:0;text-align:center">Spring frames in store now, Broadway at 46th</b>`],
a_crois:[900,1200,P('croissant'),1.75,52,48,`<b style="font:400 150px/1 Abril Fatface;color:#5a2408;top:80px;left:60px">Still<br>warm.</b><b style="font:600 48px Poppins;color:#5a2408;bottom:80px;left:64px">Maison Perl<br><span style="font-weight:400">Open until 2 am</span></b>`],
a_cam:[1600,900,P('Camera_01'),1.5,28,52,`<b style="font:800 130px/.95 Poppins;right:80px;top:200px;text-align:right">Look<br>longer.</b><b style="font:600 46px Poppins;right:84px;bottom:110px">Dorota Lis, prints</b>`],
a_chair:[900,1200,P('mid_century_lounge_chair'),1.45,50,58,`<b style="font:600 120px/1 Jost;top:80px;left:70px">Sit<br>down.</b><b style="font:600 50px Jost;bottom:70px;left:74px">Nordhus Furniture</b>`],
a_uke:[900,1200,P('Ukulele_01'),1.3,50,66,`<b style="font:400 170px/.9 Limelight;top:70px;left:0;right:0;text-align:center;color:#ffe9b8">Low<br>Tide</b><b style="font:600 40px Jost;bottom:60px;left:0;right:0;text-align:center">A NEW MUSICAL<br>LYLE THEATRE, 45TH STREET</b>`],
a_pocket:[900,1200,P('pocket_watch'),1.35,50,62,`<b style="font:italic 500 118px/1 Playfair Display;top:80px;left:0;right:0;text-align:center;color:#ffdd9a">The Last<br>Quarter Hour</b><b style="font:600 38px Jost;bottom:64px;left:0;right:0;text-align:center;letter-spacing:.08em">PREVIEWS BEGIN MARCH 3</b>`],
a_game:[1600,900,P('gamepad'),1.55,38,52,`<b style="font:900 200px/.84 Archivo;font-stretch:125%;right:60px;top:90px;text-align:right">PLAYER<br>ONE</b><b style="font:700 48px Archivo;right:66px;bottom:80px">Arcade floor open late</b>`],
a_tea:[1600,900,P('tea_set_01'),2.0,60,55,`<b style="font:500 150px/1 Playfair Display;color:#26402f;left:90px;top:100px">Alder & Fen</b><b style="font:400 50px Jost;color:#26402f;left:98px;top:280px">Tea, properly</b>`],
b_lake:[1600,900,G('lakeside'),1,50,50,`<b style="font:800 170px/.9 Poppins;left:80px;top:110px">Go quiet.</b><b style="font:600 50px Poppins;left:86px;bottom:80px">Northline Rail, two hours upstate</b>`],
b_fall:[1600,900,G('sunny_vondelpark'),1,50,40,`<b style="font:italic 500 190px/1 Playfair Display;left:0;right:0;text-align:center;top:270px">October</b><b style="font:600 44px Jost;left:0;right:0;text-align:center;bottom:90px;letter-spacing:.1em">ONLY IN CINEMAS</b>`],
b_fog:[900,1200,G('misty_pines'),1,50,50,`<b style="font:700 168px/.92 Oswald;left:0;right:0;text-align:center;top:420px;color:#0b0f0b">THE<br>TREELINE</b><b style="font:500 40px Oswald;left:0;right:0;text-align:center;bottom:80px;letter-spacing:.12em">NEW SEASON FRIDAY</b>`],
b_ravine:[900,1200,G('xanderklinge'),1,50,50,`<b style="font:800 120px/.95 Poppins;left:60px;top:70px">Get<br>muddy.</b><b style="font:800 54px Poppins;left:64px;bottom:70px">CAIRN outdoor</b>`],
b_birch:[1600,900,G('birchwood'),1,50,55,`<b style="font:400 230px/.85 Bebas Neue;left:80px;bottom:90px">WINTER<br>COATS, 40% OFF</b><b style="font:600 50px Poppins;right:80px;top:70px">Lofgren</b>`],
b_moat:[900,1200,G('dresden_moat'),1,60,50,`<b style="font:500 104px/1 Playfair Display;left:60px;top:80px">Dorota Lis</b><b style="font:400 46px/1.25 Jost;left:64px;top:220px">Photographs<br>Sixteen prints on show</b>`],
b_path:[900,1200,G('snowy_forest_path_01'),1,50,50,`<b style="font:900 190px/.84 Archivo;font-stretch:62%;left:0;right:0;text-align:center;bottom:150px">COLD<br>FRONT</b><b style="font:700 40px Archivo;left:0;right:0;text-align:center;bottom:70px">ON TOUR, SOLD OUT</b>`],
c_type1:[1600,900,'',1,0,0,`<i style="background:#e3132b"></i><b style="font:900 330px/.8 Archivo;font-stretch:70%;left:60px;top:110px">HALF<br>PRICE</b><b style="font:800 70px Archivo;right:70px;bottom:110px;text-align:right">Tickets for<br>tonight</b>`],
c_type2:[900,1200,'',1,0,0,`<i style="background:radial-gradient(circle at 50% 38%,#ffd23c,#ff8a00 70%)"></i><b style="font:400 190px/.92 Abril Fatface;color:#7a0c1e;left:0;right:0;text-align:center;top:170px">Matinee<br>Girls</b><b style="font:600 50px Jost;color:#7a0c1e;left:0;right:0;text-align:center;bottom:150px">THE LONG-RUNNING<br>SMASH</b>`],
c_type3:[1600,900,'',1,0,0,`<i style="background:linear-gradient(110deg,#0a1fd6,#00b7ff)"></i><b style="font:800 210px/.9 Poppins;left:80px;top:180px">talk more.</b><b style="font:600 60px Poppins;left:90px;bottom:150px">Unlimited everything, one bill. tellu</b>`],
c_type4:[1600,900,'',1,0,0,`<i style="background:#fafafa"></i><b style="font:900 260px/.85 Archivo;font-stretch:125%;color:#111;left:70px;top:190px">BASIC</b><b style="font:600 56px Archivo;color:#111;left:80px;bottom:180px">Good T-shirts. Three floors of them.</b>`],
}
const signs={ // name:[w,h,css bg, html]
lantern:[1024,512,'#b81408',`<b style="font:900 230px 'Noto Serif TC';color:#160300;left:60px;top:20px;line-height:1">九<br>份</b><b style="font:900 230px 'Noto Serif TC';color:#160300;left:570px;top:20px;line-height:1">茶<br>樓</b>`],
j_tea:[700,900,'#7d130d',`<b style="font:900 560px/1 'Noto Serif TC';color:#f1c46a;left:70px;top:150px">茶</b>`],
j_yellow:[1600,420,'#f2b90c',`<b style="font:900 225px/1 'Noto Serif TC';color:#1b0d05;left:0;right:0;text-align:center;top:70px">九份芋圓老店</b>`],
j_vert:[360,1300,'#a4180f',`<b style="font:900 235px/1.18 'Noto Serif TC';color:#ffe3a6;left:62px;top:60px">山<br>城<br>小<br>吃</b>`],
j_vert2:[360,1000,'#20150d',`<b style="font:900 250px/1.2 'Noto Serif TC';color:#e8a64a;left:55px;top:40px">觀<br>海<br>亭</b>`],
j_white:[360,1000,'#e9e2d0',`<b style="font:900 240px/1.25 'Noto Serif TC';color:#a81a12;left:60px;top:30px">手<br>工<br>皂</b>`],
j_small:[900,420,'#0d3b33',`<b style="font:900 250px/1 'Noto Serif TC';color:#f3e3bd;left:0;right:0;text-align:center;top:80px">山海茶</b>`],
s_flors:[1600,260,'#0f3a2a',`<b style="font:400 170px/1 Limelight;color:#f4e6c4;left:0;right:0;text-align:center;top:40px">Flors Carolina</b>`],
s_cafe:[1600,260,'#5b1212',`<b style="font:400 170px/1 Abril Fatface;color:#f6dfae;left:0;right:0;text-align:center;top:35px">Cafè de l'Òpera</b>`.replace("de l'Òpera",'Miralles')],
s_llib:[1600,260,'#1b2433',`<b style="font:500 160px/1 Playfair Display;color:#efe6d3;left:0;right:0;text-align:center;top:35px">Llibreria</b>`],
s_past:[1600,260,'#e8dcc0',`<b style="font:italic 500 160px/1 Playfair Display;color:#5c2314;left:0;right:0;text-align:center;top:35px">Pastisseria Boix</b>`],
s_farm:[1600,260,'#10573a',`<b style="font:600 160px/1 Jost;color:#fff;left:0;right:0;text-align:center;top:40px">Farmàcia</b>`],
s_hotel:[300,1300,'#141414',`<b style="font:600 200px/1.15 Jost;color:#ffe2a8;left:70px;top:30px;width:160px;text-align:center">H<br>O<br>T<br>E<br>L</b>`],
n_deli:[1600,260,'#0b0b0c',`<b style="font:900 135px/1 Archivo;font-stretch:115%;color:#ffd76a;left:0;right:0;text-align:center;top:45px">STAR DELI & GRILL</b>`],
n_gifts:[1600,260,'#c8102e',`<b style="font:900 150px/1 Archivo;font-stretch:75%;color:#fff;left:0;right:0;text-align:center;top:45px">GIFTS LUGGAGE I ♥ NY</b>`.replace('I ♥ NY','PHONES')],
n_thea:[1600,260,'#f7f2e6',`<b style="font:400 190px/1 Bebas Neue;color:#101010;left:0;right:0;text-align:center;top:40px">LOW TIDE  A NEW MUSICAL</b>`],
}
const b=await chromium.launch({channel:'chrome'});const p=await b.newPage({viewport:{width:1600,height:1300}});await p.goto('about:blank')
const css=`<link rel=stylesheet href="${F}"><style>*{margin:0}body{color:#fff;background:#000}div{position:absolute;inset:0 auto auto 0;overflow:hidden}b{position:absolute;white-space:nowrap;font-synthesis:none;text-shadow:0 0 1px #0003}i{position:absolute;inset:0}</style>`
for(const [k,[w,h,im,s,x,y,t]] of Object.entries(ads)){if(process.argv[2]==='signs')break;const z=Math.max(w,h)*s
 await p.setContent(css+`<div style="width:${w}px;height:${h}px;${im?`background:url(${im}) ${x}% ${y}%/${s===1?'cover':z+'px'} no-repeat #888`:''}">${k[0]==='b'?'<i style="background:linear-gradient(#0003,#0000 40%,#0005)"></i>':''}${t}</div>`,{waitUntil:'networkidle'});await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:`ads/${k}.jpg`,type:'jpeg',quality:90,clip:{x:0,y:0,width:w,height:h}})}
for(const [k,[w,h,bg,t]] of Object.entries(signs)){await p.setContent(css+`<div style="width:${w}px;height:${h}px;background:${bg}">${t}</div>`,{waitUntil:'networkidle'});await p.screenshot({path:`ads/z_${k}.jpg`,type:'jpeg',quality:90,clip:{x:0,y:0,width:w,height:h}})}
// rooms behind windows: crops of real interiors, then curtains for homes
const crops=[['comfy_cafe',.1],['comfy_cafe',.55],['decor_shop',.2],['decor_shop',.7],['bush_restaurant',.35],['cinema_lobby',.5],['entrance_hall',.3],['hotel_room',.15],['hotel_room',.6],['lebombo',.4]]
const srcs={};for(const [n] of crops)srcs[n]=u(`hdr/${n}.jpg`)
await p.setContent('<canvas id=c></canvas>')
for(const [i,[n,x]] of crops.entries()){const d=await p.evaluate(async({s,x,home})=>{window.C??={};const im=C[s.length]??=await new Promise(r=>{const i=new Image;i.onload=()=>r(i);i.src=s});const c=document.getElementById('c');c.width=768;c.height=home?1024:640;const g=c.getContext('2d'),W=im.width,H=im.height,sh=H*(home?.36:.3),sw=sh*c.width/c.height;g.drawImage(im,x*W,H*(home?.3:.36),sw,sh,0,0,c.width,c.height);
 if(home){for(const side of[0,1]){const w=c.width*(.2+Math.random()*.16);for(let i=0;i<w;i++){const f=.72+.28*Math.sin(i/9+Math.sin(i/23)*2);const X=side?c.width-1-i:i;g.fillStyle=`rgb(${225*f},${208*f},${178*f})`;g.fillRect(X,0,1,c.height)}}const q=g.createLinearGradient(0,0,0,c.height);q.addColorStop(0,'#0000');q.addColorStop(1,'#0007');g.fillStyle=q;g.fillRect(0,0,c.width,c.height)}
 return c.toDataURL('image/jpeg',.85)},{s:srcs[n],x,home:i>=6});fs.writeFileSync(`win/w${i}.jpg`,Buffer.from(d.split(',')[1],'base64'))}
await b.close()
