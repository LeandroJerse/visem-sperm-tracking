import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const root=process.cwd();
const runtime='C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1119-907-0_26.1119.907.0_x64__3k8sg7r9htsxt/dependencies';
process.env.RUNTIME_NODE_MODULES=runtime+'/node/node_modules';
const skill='C:/Users/leand/.codex/plugins/cache/openai-primary-runtime/presentations/26.1119.11507/skills/presentations';
const {Presentation,PresentationFile}=await import(pathToFileURL(runtime+'/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs'));
const {finalizePresentation}=await import(pathToFileURL(skill+'/container_tools/artifact_tool_utils.mjs'));
const out=path.join(root,'analise/defesa_20261123');
const temp=path.join(root,'tmp/defesa_20261123'); await fs.mkdir(temp,{recursive:true});
const specs=JSON.parse(await fs.readFile(path.join(out,'slides.json'),'utf8'));
const p=Presentation.create({slideSize:{width:1280,height:720}});
function text(s,value,left,top,width,height,size,color='#17324D',bold=false){
 const o=s.shapes.add({geometry:'textbox',position:{left,top,width,height},fill:'none',line:{fill:'none',width:0}});
 o.text=value; o.text.style={fontFamily:'Arial',fontSize:size,color,bold}; return o;
}
for(const [i,d] of specs.entries()){
 const s=p.slides.add();s.background.fill='#F7F8FA';
 text(s,d.title,64,i===0?140:48,1152,i===0?180:112,i===0?56:42,'#17324D',true);
 if(d.chart){
  s.charts.add('bar',{position:{left:70,top:180,width:1130,height:430},categories:d.chart.categories.map(v=>v.replace(/ /, String.fromCharCode(10))),series:d.chart.series.map(v=>({...v,values:v.values.map(n=>Number(n.toFixed(3)))})),hasLegend:false,dataLabels:{showValue:true,position:'outEnd',textStyle:{typeface:'Arial',fontSize:22}},yAxis:{minimumScale:0,maximumScale:1,textStyle:{typeface:'Arial',fontSize:18}},xAxis:{textStyle:{typeface:'Arial',fontSize:18}},});
 }else{
  d.body.forEach((v,j)=>text(s,v,72,(i===0?390:210)+j*(i===0?65:88),1125,78,i===0?28:30,'#374151'));
 }
 text(s,`${i+1} / ${specs.length}`,1140,667,90,28,18,'#64748B');
 s.speakerNotes.text=d.note+'\nFonte: '+d.source;
 const image=await s.export({format:'png'}); await fs.writeFile(path.join(temp,`slide_${i+1}.png`),new Uint8Array(await image.arrayBuffer()));
}
const candidatePath=path.join(temp,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(candidatePath);
const result=await finalizePresentation({workspaceDir:root,candidatePath,finalPath:path.join(out,'defesa_comparacao_final.pptx'),pythonExecutable:runtime+'/python/python.exe',integrityValidatorPath:skill+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:skill+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-heading-fit'],explicitTotalSlideCount:14,materializeLiteralChartWorkbooks:true,requiredNativeChartOwnerSlides:[5],fontPolicy:{basis:'design',families:['Arial']},verifyArtifactToolImport:true,receiptPath:path.join(temp,'validation_final.json')});
console.log(JSON.stringify(result));





