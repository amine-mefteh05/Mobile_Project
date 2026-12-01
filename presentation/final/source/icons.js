const fs=require('fs'),path=require('path'),sharp=require('sharp');
const D='C:/Users/lenovo/AndroidStudioProjects/UniMate/app/src/main/res/drawable';
const names=process.argv[2].split(','); const colors=JSON.parse(process.argv[3]);
(async()=>{for(const n of names){const x=fs.readFileSync(path.join(D,n+'.xml'),'utf8');
 const vw=+x.match(/viewportWidth="([\d.]+)"/)[1], vh=+x.match(/viewportHeight="([\d.]+)"/)[1];
 const paths=[...x.matchAll(/<path([\s\S]*?)\/>/g)].map(m=>m[1]);
 for(const [cn,col] of Object.entries(colors)){
  let body=paths.map(p=>{const d=(p.match(/pathData="([^"]+)"/)||[])[1]; const stroke=/strokeColor/.test(p); const sw=(p.match(/strokeWidth="([\d.]+)"/)||[])[1]||2;
   const fill=/fillColor/.test(p)&&!/fillColor="@android:color\/transparent"/.test(p);
   const fr=/fillType="evenOdd"/.test(p)?' fill-rule="evenodd"':'';
   return `<path d="${d}" fill="${fill?'#'+col:'none'}"${fr} ${stroke?`stroke="#${col}" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round"`:''}/>`}).join('');
  const svg=`<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 ${vw} ${vh}">${body}</svg>`;
  await sharp(Buffer.from(svg)).png().toFile(`icons/${n}_${cn}.png`);
 }}console.log('ok')})();
