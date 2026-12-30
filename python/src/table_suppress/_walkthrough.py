"""An offline walkthrough of an actual verified decision. All material is private."""
import json


def _html(rows, gaps, report, primary):
    # Embed only numeric counts, boolean masks and fixed policy choices.
    # Never interpolate source labels or a caller-supplied marker into HTML.
    p = report["policy"]
    payload = {
        "counts": rows, "primary": primary, "gaps": gaps,
        "minimum": p["min_values"], "threshold": p["threshold"],
        "zero": p["suppress_zero"], "known": p["known_totals"], "add": p["add_totals"],
        "extra": report["additional_cells"], "sum": report["hidden_sum"],
    }
    return _PAGE.replace("__DATA__", json.dumps(payload, separators=(",", ":")))


_PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>TableSuppress | Private review</title>
<style>
*{box-sizing:border-box}body{font:17px/1.5 system-ui;background:#f3f6f4;color:#153831;margin:0}
main{background:white;margin:4vh auto;padding:clamp(16px,4vw,40px);max-width:820px}
small{color:#913d0c;letter-spacing:.09em;font-weight:700}h1{font-size:1.55rem;line-height:1.2}
div{overflow:auto;max-height:55vh}table{width:100%;font-variant-numeric:tabular-nums;
border-collapse:collapse}td,th{text-align:right;border:2px solid white;padding:.65em 1em}
th{background:#dde7e3}td{background:#f0f4f2}.first{background:#fce2bd;color:#652c00}
.extra{background:#b9e7dc}.hidden,button{background:#07584e;color:white}
nav{display:flex;align-items:center;gap:1em;margin-top:22px}button{border:0;padding:12px;
border-radius:6px;font:inherit;cursor:pointer}button:disabled{opacity:.4}span{margin-right:auto}
</style>
<main><small>PRIVATE REVIEW · CONTAINS ORIGINAL COUNTS</small>
<section aria-live="polite"><h1></h1><p></p><div><table></table></div></section>
<nav><span></span><button id="prev">Back</button><button id="next">Next</button></nav>
<p>Keep this page private. The check applies only to this table and its declared totals.</p>
</main><script>
const d=__DATA__, rows=d.counts, cols=rows[0].length;
const count=d.primary.filter(Boolean).length;
const steps=[
 ["Original counts","Known totals: "+d.known+". Totals to display: "+d.add+"."],
 ["Find the small counts",count+" primary gaps. The threshold is "+d.threshold+
 (d.zero?" including zero.":" excluding zero.")+" This preview is unchecked."],
 ["Check the whole table",d.extra+" additional gaps in green. The engine minimises the number "+
 "of gaps, then their sum ("+d.sum+"), then uses input order."],
 ["Verified result","Every hidden count has at least "+d.minimum+
 " possible values under the policy. All gaps now use one marker."]];
const sum=x=>x.reduce((a,b)=>a+b,0), get=s=>document.querySelector(s);
let step=0;
function draw(){
  get("h1").textContent=steps[step][0];get("p").textContent=steps[step][1];
  const row=["both","row"].includes(d.add), col=["both","column"].includes(d.add);
  const head=x=>"<th>"+x+"</th>";
  let html="<tr>"+head("Row")+rows[0].map((_,j)=>head(j+1)).join("")+(row?head("Total"):"")+"</tr>";
  rows.forEach((r,i)=>{
    html+="<tr>"+head(i+1);
    r.forEach((v,j)=>{
      const k=i*cols+j, hide=(step===1&&d.primary[k])||(step>=2&&d.gaps[k]);
      const kind=step===3?"hidden":d.primary[k]?"first":"extra";
      html+=hide?'<td class="'+kind+'">'+(step===2&&!d.primary[k]?"Extra":"[c]")+"</td>":"<td>"+v+"</td>";
    });
    html+=(row?head(sum(r)):"")+"</tr>";
  });
  if(col)html+="<tr>"+head("Total")+rows[0].map((_,j)=>head(sum(rows.map(r=>r[j])))).join("")+
    (row?head(sum(rows.map(sum))):"")+"</tr>";
  get("table").innerHTML=html;get("span").textContent=(step+1)+" / 4";
  get("#prev").disabled=step===0;get("#next").disabled=step===3;
}
get("#prev").onclick=()=>{step--;draw()};get("#next").onclick=()=>{step++;draw()};draw();
</script></html>"""
