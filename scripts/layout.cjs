'use strict';
// Geometry in inches; type in points. No preset palette, fonts or layout.
const finite=(n,label)=>{if(!Number.isFinite(n))throw Error(`Invalid ${label}`);return n};
function tokens({width,height,fonts,sizes,colors,margin=0.5,gap=0.25}){
 for(const [k,v] of Object.entries({width,height,margin,gap})) finite(v,k);
 if(width<=2*margin||height<=2*margin||margin<0||gap<0)throw Error('Invalid canvas');
 if(!fonts||!sizes||!colors)throw Error('Provide project-specific fonts, sizes and colors');
 for(const n of Object.values(sizes))if(!Number.isFinite(n)||n<20)throw Error('Minimum type size is 20 pt');
 for(const f of Object.values(fonts))if(typeof f!=='string'||!f.trim())throw Error('Invalid font');
 for(const c of Object.values(colors))if(!/^[0-9A-Fa-f]{6}$/.test(c))throw Error('Colors must be six hex digits');
 return {width,height,fonts:{...fonts},sizes:{...sizes},colors:{...colors},margin,gap,advisories:[...(new Set(Object.values(fonts)).size>3?['More than three named font families; check the font limit']:[]),...(new Set(Object.values(sizes)).size>3?['More than three authored sizes; review preference']:[])]};
}
function rect(x,y,w,h){for(const [k,v] of Object.entries({x,y,w,h}))finite(v,k);if(w<=0||h<=0)throw Error('Nonpositive extent');return{x,y,w,h}}
function split(r,weights,gap=0,axis='x'){
 if(!['x','y'].includes(axis)||!Array.isArray(weights)||!weights.length||weights.some(w=>!Number.isFinite(w)||w<=0)||!Number.isFinite(gap)||gap<0)throw Error('Invalid split');
 rect(r.x,r.y,r.w,r.h); const len=(axis==='x'?r.w:r.h)-gap*(weights.length-1),sum=weights.reduce((a,b)=>a+b,0);if(len<=0)throw Error('No usable space');let p=r[axis];return weights.map(w=>{const n=len*w/sum;const q=axis==='x'?rect(p,r.y,n,r.h):rect(r.x,p,r.w,n);p+=n+gap;return q});
}
function text(slide,t,value,r,{font='body',size='body',color='text',...opts}={}){
 if(!(font in t.fonts)||!(size in t.sizes)||!(color in t.colors))throw Error('Unknown token role');
 for(const k of ['x','y','w','h','fontFace','fontSize','color','fit','shrinkText'])if(k in opts)throw Error(`Protected option ${k}`);
 slide.addText(value,{margin:0,breakLine:false,...opts,...rect(r.x,r.y,r.w,r.h),fontFace:t.fonts[font],fontSize:t.sizes[size],color:t.colors[color]});
}
function geometry(items,width,height){const issues=[];items.forEach((a,i)=>{rect(a.x,a.y,a.w,a.h);if(a.x< -1e-6||a.y< -1e-6||a.x+a.w>width+1e-6||a.y+a.h>height+1e-6)issues.push({kind:'outside',id:a.id});for(const b of items.slice(0,i)){const w=Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x),h=Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y);if(w>1e-6&&h>1e-6)issues.push({kind:'overlap_candidate',ids:[b.id,a.id],area:w*h});}});return issues}
module.exports={tokens,rect,split,text,geometry};
// Native horizontal bar chart: only nonnegative comparable quantities, zero baseline.
function bars(slide,t,r,labels,values,{seriesName='Value',max,format='0.##',color='accent',labelSize='body'}={}){
 if(!Array.isArray(labels)||!labels.length||labels.length!==values.length||labels.some(x=>typeof x!=='string')||values.some(v=>!Number.isFinite(v)||v<0))throw Error('Expected aligned nonnegative comparable values');
 if(max!==undefined&&(!Number.isFinite(max)||max<=0||max<Math.max(...values)))throw Error('Invalid axis maximum');
 if(!(color in t.colors)||!(labelSize in t.sizes))throw Error('Unknown chart token');
 slide.addChart('bar',[{name:seriesName,labels,values}],{...rect(r.x,r.y,r.w,r.h),barDir:'bar',barGrouping:'clustered',showLegend:false,showValue:true,showTitle:false,chartColors:[t.colors[color]],catAxisLabelFontFace:t.fonts.body,catAxisLabelFontSize:t.sizes[labelSize],valAxisLabelFontFace:t.fonts.body,valAxisLabelFontSize:t.sizes[labelSize],dataLabelFormatCode:format,dataLabelPosition:'outEnd',dataLabelColor:t.colors.text,dataLabelFontSize:t.sizes[labelSize],dataLabelFontFace:t.fonts.body,valAxisMinVal:0,...(max===undefined?{}:{valAxisMaxVal:max}),valGridLine:{style:'none'}});
}
// Native line between supplied endpoints, direction is determined by caller, not inferred.
function connector(slide,t,a,b,{color='text',width=1,arrow=false}={}){
 for(const [k,v] of Object.entries({ax:a.x,ay:a.y,bx:b.x,by:b.y,width}))finite(v,k);if(width<=0||!(color in t.colors)||a.x===b.x&&a.y===b.y)throw Error('Invalid connector');
 slide.addShape('line',{x:Math.min(a.x,b.x),y:Math.min(a.y,b.y),w:Math.abs(b.x-a.x),h:Math.abs(b.y-a.y),flipH:b.x<a.x,flipV:b.y<a.y,line:{color:t.colors[color],width,...(arrow?{endArrowType:'triangle'}:{})}});
}
module.exports.bars=bars;module.exports.connector=connector;
// Explicit content region below title. Caller chooses margins and gaps; no forced centering.
function contentRegion(t,{titleBottom,bottomMargin=t.margin,gap=t.gap,left=t.margin,right=t.margin}={}){
 for(const [k,v] of Object.entries({titleBottom,bottomMargin,gap,left,right})) {finite(v,k);if(v<0)throw Error('Negative '+k)}
 return rect(left,titleBottom+gap,t.width-left-right,t.height-titleBottom-gap-bottomMargin);
}
function alignBlock(region,height,alignment='center'){
 rect(region.x,region.y,region.w,region.h);finite(height,'height');if(height<=0||height>region.h||!['start','center','end'].includes(alignment))throw Error('Invalid block fit');
 return rect(region.x,region.y+({start:0,center:.5,end:1}[alignment])*(region.h-height),region.w,height);
}
module.exports.contentRegion=contentRegion;module.exports.alignBlock=alignBlock;
