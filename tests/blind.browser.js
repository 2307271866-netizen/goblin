(function checkBlind({rounds,arms}){
  const assert=(yes,message)=>{if(!yes)throw new Error(message)};
  const get=id=>document.getElementById(id);
  const cards=()=>Array.from(get("cards").children);
  const chosen=()=>cards().filter(c=>c.getAttribute("aria-pressed")==="true").length;
  let download=null;
  const url=URL.createObjectURL;
  URL.createObjectURL=blob=>{download=blob;return url.call(URL,blob)};
  HTMLAnchorElement.prototype.click=function(){};
  window.confirm=()=>true;
  assert(get("jump").options.length===rounds && cards().length===arms,"load");
  for(let i=0;i<rounds;i++){
    assert(!chosen() && get("jump").selectedIndex===i,"progress");
    assert(document.documentElement.scrollWidth<=innerWidth,"page width "+i);
    assert(cards().every(c=>c.scrollWidth<=c.clientWidth+1 && c.innerText.trim()),"card width "+i);
    if(!get("history").hidden){
      get("history").click();
      assert(cards().every(c=>c.querySelector(".history")),"missing history");
      assert(document.documentElement.scrollWidth<=innerWidth,"history width");
      get("history").click();
    }
    if(!i){
      cards()[0].click();cards()[1].click();
      assert(chosen()===2,"multiple");
      get("none").click();assert(!chosen(),"exclusive none");
      cards()[0].click();
      assert(chosen()===1 && get("none").getAttribute("aria-pressed")==="false","restore");
    }else if(i===1)get("none").click();
    if(i+1<rounds){
      scrollTo(0,document.documentElement.scrollHeight);
      get("next").click();
      assert(scrollY===0 && document.activeElement===get("request"),"focus and scroll");
    }
  }
  assert(get("next").disabled,"past end");
  get("jump").value=0;get("jump").dispatchEvent(new Event("change"));
  assert(chosen()===1 && get("prev").disabled,"navigation");
  get("export").click();
  assert(download && download.type==="application/json" && download.size>100,"export");
  get("reveal").click();
  assert(get("results").innerText.includes("入选") && get("none").disabled,"results");
  assert(cards().every(c=>c.disabled),"locked");
  get("next").click();assert(cards().every(c=>c.disabled),"remain locked");
  assert(get("none").getAttribute("aria-pressed")==="true","retain none");
  return JSON.stringify({width:innerWidth,rounds,arms});
})
