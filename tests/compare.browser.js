(trial => {
 const check=(test,label)=>{if(!test)throw Error(label)};
 const board=trial.material;
 let copied="",saved="";
 Object.defineProperty(navigator,"clipboard",{configurable:true,value:{writeText:t=>{copied=t}}});
 URL.createObjectURL=blob=>{saved=blob;return 'blob:local-test'};
 HTMLAnchorElement.prototype.click=function(){check(this.download.endsWith(".svg"),"download name")};
 const click=(id)=>$(id).click();
 const choose=(i,j)=>controls.children[i].children[j+1].click();
 function checkWidth(){
  check(document.documentElement.scrollWidth<=innerWidth,"overflow");
 }
 check(Object.getOwnPropertyDescriptor(navigator,"clipboard").value===navigator.clipboard,"clipboard stub");
 check(data===posters,"start");checkWidth();
 const combos=()=>{
  let count=0;
  for(let a=0;a<3;a++)for(let b=0;b<3;b++)for(let c=0;c<3;c++){
   click("reset");
   [a,b,c].forEach((v,i)=>choose(i,v));
   check(!$("output").disabled,"output ready");
   check($("progress").innerText.includes("3 / 3"),"progress");
   click("copy");
   check(copied===$("feedback").textContent,"feedback copy");
   if(data===posters){
    const svg=preview.querySelector("svg");
    check(svg.querySelector("title").textContent.includes(headings[c]),"title");
    check(svg.querySelector("rect").getAttribute("fill")===colors[b][0],"color");
    const xml=new DOMParser().parseFromString(artwork([a,b,c],"Print"),"image/svg+xml");
    check(!xml.querySelector("parsererror"),"valid SVG export");
    click("output");check(saved.size>2500&&saved.type.startsWith("image/svg+xml"),"download");
   }else{
    const text=[a,b,c].map((v,i)=>data.parts[i].options[v]);
    check([...preview.querySelectorAll("span")].map(e=>e.textContent).join("\n")===text.join("\n"),"text preview");
    click("output");check(copied===text.join("\n"),"exact copy");
   }
   count++;
  }
  return count;
 };
 const postersChecked=combos();
 click("reset");choose(0,1);click("copy");
 check(!copied.includes("深海蓝")&&!copied.includes("海风翻书")&&copied.includes("待定"),"no default leakage");
 const before=copied;click("reject");click("copy");
 check(copied.includes("都不合适")&&$("output").disabled,"reject");
 click("undo");click("copy");check(copied===before,"undo");
 click("custom");check($("editor").open,"dialog");
 check($("editor").scrollWidth<=$("editor").clientWidth,"editor overflow");
 count.value="2";flipCount();
 click("add");check(fields.children.length===4,"add");
 fields.lastChild.querySelector("button").click();check(fields.children.length===3,"remove");
 fields.children[0].querySelector("textarea").value="<b>星</b> & 好";
 $("form").requestSubmit();
 check(versions.children.length===2&&data!==posters,"2 versions");
 versions.children[0].querySelector("button").click();
 check(preview.innerHTML.includes("&lt;b&gt;星")&&!preview.querySelector("b"),"inert input");checkWidth();
 start(validate(board));
 const textChecked=combos();
 click("reset");
 versions.children[1].querySelector("button").click();choose(1,0);choose(2,1);click("copy");
 check(copied===trial.feedback.split("\n").slice(0,2).join("\n"),"feedback handoff");
 checkWidth();
 return JSON.stringify({postersChecked,textChecked,copy:"stubbed",saved:"stubbed",width:innerWidth});
})
