const fs=require('fs'),vm=require('vm'),assert=require('assert')
const path=process.argv[2]||__dirname+'/preview.html'
const html=fs.readFileSync(path,'utf8')
const elements={}
function elem(id){
 if(!(id in elements))elements[id]={children:Array.from({length:{order:2,delivery:3,advice:2}[id]||0},()=>({setAttribute(){}}))};
 return elements[id];
}
const document={getElementById:elem,querySelector(selector){assert.equal(selector,'#data');return {textContent:html.split('application/json">')[1].split('</script>')[0]}},querySelectorAll(){return[]}}
const run=html.split('<script>')[1].split('</script>')[0]
vm.runInNewContext(run+`
console.log(by('stats').innerHTML.replace(/<[^>]*>/g,' '),by('key').innerHTML.replace(/<[^>]*>/g,' '),by('checks').innerHTML.replace(/<[^>]*>/g,' '));
for(let o=0;o<=1;o++)for(let p=0;p<=1;p++)for(let d=0;d<=2;d++){
 for(let [k,s] of [['order',o],['advice',p],['delivery',d]])by(k).children[s].onclick();
 assert.equal((by('grid').innerHTML.match(/<tr /g)||[]).length,16)
 assert.equal((by('clerk').innerHTML.match(/<tr>/g)||[]).length,7)
 assert.equal((by('budget').innerHTML.match(/<tr>/g)||[]).length,18)
 assert.equal((by('indirect').innerHTML.match(/<tr>/g)||[]).length,6)
 if(!p&&!d)panels.push({check:by('checks').innerHTML,clerks:by('clerk').innerHTML,budget:by('budget').innerHTML,indirect:by('indirect').innerHTML})
 for(let i=0;i<16;i++){
  select(i)
  const h=history(i)
  const ids=[h.D,h.A,h.b[0][p],h.b[1][p],h.c[0],h.c[1]].map(c=>c?.id)
  ids.filter(x=>x).forEach(id=>assert(by('case').innerHTML.includes(id)))
  results.push({ord:o,peer:p,mode:modes[d],hist:h.name+h.i+h.j,ids,outcome:[...h.b.flat(),...h.c].map(answer)})
 }
}
exports.results=results;exports.panels=panels
`,{document,assert,console,results:[],panels:[],exports})
assert.equal(exports.results.length,192)
fs.writeFileSync(__dirname+'/render.json',JSON.stringify(exports.results))
fs.writeFileSync(__dirname+'/panels.json',JSON.stringify(exports.panels))
console.log('192 paths checked.')
