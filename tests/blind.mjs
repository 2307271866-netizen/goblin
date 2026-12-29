// Run after benchmarks/report.py. In-memory DOM substitute for logic checks only.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";
class Element {
  children = [];
  attrs = {};
  raw = "";
  get textContent(){ return this.raw+this.children.map(x=>x.textContent).join("") }
  set textContent(v){ this.children=[];this.raw=v }
  setAttribute(k,v){ this.attrs[k] = String(v) }
  append(...kids){ this.children.push(...kids) }
  add(node){ this.append(node) }
  replaceChildren(){ this.children = [] }
  click(){ if (!this.disabled) this.onclick?.() }
}
for (const [file, count, arms, id] of [["blind",19,4,"pilot-0.1.0"],
   ["dialogues",12,4,"dialogues-0.2.0"],["decisions",9,3,"decisions-0.3.0"],
   ["judgment",7,2,"judgment-1.0.0"],["current",19,4,"current-1.0.0"]]){
const page=readFileSync(new URL("../dist/"+file+".html", import.meta.url), "utf8");
const nodes = Object.fromEntries(Array.from(page.matchAll(/id="(\w+)"/g), m => [m[1],new Element()]));
const document = {getElementById:id=>nodes[id],createElement:()=>new Element()};
let saved;
const URLStub = {createObjectURL:b=>{saved=b;return "blob:fake"},revokeObjectURL(){}};
const state = vm.createContext({document,Option:Element,confirm:()=>true,URL:URLStub,Blob,setTimeout});
vm.runInContext(page.match(/<script>([\s\S]+)<\/script>/)[1],state);
const answers = vm.runInContext("answers",state);
assert.equal(nodes.jump.children.length,count);
const cards=()=>nodes.cards.children;
const pressed=b=>b.attrs["aria-pressed"]==="true";
const orders=vm.runInContext("orders",state);
const display = text=>file==="judgment"?text.replace(/^> /gm,"").replace(/\*\*(.*?)\*\*/g,"$1"):text;
for(let i=0;i<count;i++){
  nodes.jump.onchange({target:{value:i}});
  assert.equal(cards().length,arms);
  assert.deepEqual(cards().map(b=>b.children[1].textContent).sort(),
                   Object.values(answers).map(a=>display(a[i])).sort());
  assert.ok(cards().every(b=>b.children[0].textContent.length===1));
  assert.equal(nodes.history.hidden, file==="judgment"?i!==3:file!=="dialogues" || i%3===0);
  if(file==="judgment" && i===3){
    assert.deepEqual(orders[i],orders[i-1]);
    nodes.history.click();
    assert.ok(cards().every((b,j)=>b.children[2].textContent.endsWith(answers[orders[i][j]][i-1])));
    nodes.history.click();
  }
  if(file==="decisions"){
    assert.equal(nodes.context.textContent.includes("学号,题号"),i===8);
    assert.ok(cards().every((b,j)=>b.children[1].textContent===answers[orders[i][j]][i]));
  }
  if(file==="dialogues" && i%3===2){
    assert.deepEqual(orders[i],orders[i-1]);
    assert.deepEqual(orders[i],orders[i-2]);
    nodes.history.click();
    for(const [j,card] of cards().entries()){
      assert.equal(card.children.length,4);
      assert.ok(card.children[2].textContent.endsWith(answers[orders[i][j]][i-2]));
      assert.ok(card.children[3].textContent.endsWith(answers[orders[i][j]][i-1]));
    }
    nodes.history.click();
    assert.ok(cards().every(b=>b.children.length===2));
  }
}
nodes.jump.onchange({target:{value:0}});
const second=Math.min(arms-1,2);
cards()[0].click();cards()[second].click();
assert.equal(cards().filter(pressed).length,2);
nodes.next.click(); nodes.none.click(); nodes.prev.click();
assert.ok(pressed(cards()[second]));
nodes.export.click();
const {data,study}=JSON.parse(await saved.text());
assert.equal(study,id);
if(file==="dialogues"){
  assert.equal(data[2].scenario,"sync");
  assert.equal(data[2].turn,3);
}
assert.deepEqual(data[0].selected,[data[0].order[0],data[0].order[second]]);
assert.deepEqual(data[1].selected,["-"]);
nodes.reveal.click();
assert.ok(cards().every(b=>b.disabled));
assert.match(nodes.results.textContent,/入选/);
console.log(file+" review logic OK (DOM substitute)");
}
