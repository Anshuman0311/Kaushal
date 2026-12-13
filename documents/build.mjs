import fs from 'node:fs/promises'
import path from 'node:path'
import {Presentation,PresentationFile} from '@oai/artifact-tool'
const docs=path.resolve(process.argv[2]||'../../output/Kaushal/documents')
const deck=Presentation.create({slideSize:{width:1280,height:720}})
const dark='#103B40', green='#076854', light='#A0E5CB'
const notes=[]
function slide(note,night=false){
 const s=deck.slides.add()
 s.background.fill=night?dark:'#FFFFFF'
 s.speakerNotes.text=note
 notes.push(note)
 return s
}
function text(s,name,str,x,y,w,h,size,bold=false,color=dark,font='Arial'){
 const box=s.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}})
 box.text=str
 box.text.style={fontSize:size+'pt',typeface:font,color,bold,verticalAlignment:'middle',insets:{top:0,bottom:0,left:0,right:0},autoFit:'none'}
}
async function pic(s,id,x,y,w,h){
 s.images.add({blob:await fs.readFile(path.join(docs,'figures',id+'.png')),contentType:'image/png',alt:id+' from the Kaushal study',fit:'contain',position:{left:x,top:y,width:w,height:h}})
}
let s=slide('Open with a question. If a mathematics student forecasts sales using SQL, should a career tool recommend sales or analytics? I will use that example to show how the system works and where it can fail.',true)
text(s,'institution','HBTU KANPUR     /     DEPARTMENT OF MATHEMATICS',74,64,1100,40,16,true,light)
text(s,'name','Kaushal',68,160,1100,145,85,true,'#FFFFFF','Arial')
text(s,'topic','How skills in resumes and job advertisements shape career recommendations',74,326,1060,134,33,false,'#FFFFFF')
text(s,'author','Prakhar Mishra     /     230137003',74,545,1110,48,23,true,'#FFFFFF')
text(s,'supervisor','Supervisor: Professor Rekha Bali, Department of Mathematics, HBTU Kanpur',74,606,1140,44,17,false,light)
const rows=[
['Which jobs fit a sales forecasting project?','profile','Python, SQL, statistics and Excel','The student used SQL and Excel to forecast sales. Does the word “sales” describe the skill or the subject of the project?','Illustrative profile in the local Streamlit application','Introduce the example. Show how a student can either enter skills directly or review extracted terms from a PDF or DOCX. Keep the market set to all supported markets.'],
['Job ads account for 98% of the study','source','123,481 documents','The combined study includes 2,476 resumes and 121,005 advertisements. Most skill mentions reflect employer language.','Retained document counts from LinkedIn, Naukri and the Kaggle resume collection','There are three sources, but only one supplies resumes. The research sample and the ranking catalogue have different purposes. The latter uses 2,999 ads across 34 roles.'],
['Cleaning removed 24,852 records','clean','148,333 input rows','The pipeline aligned the three sources before checking for repeated text. Exact and near duplicates accounted for 20,007 exclusions.','Counts from the combined cleaning log','We normalized text and counted each skill once per document. For candidate pairs, a Jaccard similarity of at least 0.90 triggered the near-duplicate rule. We retained about 83.25 percent of input rows.'],
['Communication appears in nearly half the records','skills','60,333 mentions','Training appears in 37.28% of documents that mention communication, close to its overall rate of 35.17%.','Share of all 123,481 documents mentioning each skill','The joint count is 22,492. Lift divides conditional frequency by overall frequency. Here it is about 1.06, so a large pair count does not necessarily imply a strong relationship.'],
['Sales Representative ranks first','fit','46.5% fit','Two terms drive the match, sales and Excel. Data Analyst matches four terms but scores 37.7% because each role weights its own requirements.','Current fit for the illustrative profile across all supported markets','The model weights up to ten recurring terms per role. A required mention counts more than a preferred mention. We discount very common terms and use resume-family evidence when there is enough support.'],
['One word changes the ranking','score','Data Analyst moves to first place','Removing “sales” from the project leaves the analyst score at 37.7%. Sales Representative drops out of the five recommendations.','Controlled rerun with the same skills, market and experience fields','Explain the difference between 41.3 percent skill coverage and 37.7 percent fit. The latter combines 75 percent keyword coverage and 25 percent supporting evidence. The recommendation can misread the topic of a project as experience.'],
['Context improved hidden skill recovery','test','11.10 percentage points','Co-occurrence recovered 9,627 hidden terms in five guesses. Ranking by frequency recovered 7,331.','20,679 eligible test documents with one hidden term in each','Identical skill sets stayed on the same side of the train and test split. There were 98,829 training documents. The method still missed 11,052 hidden terms. This test does not estimate hiring success.'],
['The map compares labour markets','map','2019 to 2025','Select a country and year to compare its unemployment rate with the world rate. Employment uses a different denominator.','World Bank indicators using ILO estimates and Natural Earth boundaries','Unemployment is a percentage of the labour force. Employment is a percentage of people aged 15 and older. During the demo switch to employment and select India. Neither metric counts vacancies for a particular role.'],
['Historical pay depends on the benchmark','pay','Data Analyst','The model scales a role-specific pay reference using Indian or US occupational wages. Each chart uses its own currency and scale.','PLFS, US Bureau of Labor Statistics and Indeed salary references','India uses the same pay percentile across survey years. The US uses the ratio of annual medians. Survey methods and coding change. These are nominal estimates, not observed annual salaries for the exact job title.'],
]
for(const [title,id,lead,body,source,note] of rows){
 const s=slide(note)
 text(s,'headline',title,58,38,1180,112,31,true,dark,'Arial')
 if(id==='score'){
  await pic(s,id,100,153,1080,282)
  text(s,'finding',lead,74,462,1150,63,27,true,green)
  text(s,'explanation',body,74,530,1100,89,20)
 }else{
  await pic(s,id,48,162,708,465)
  text(s,'finding',lead,793,173,425,125,25,true,green)
  text(s,'explanation',body,793,310,425,290,20)
 }
 text(s,'source',source,60,655,1120,43,14,false,'#436364')
}
s=slide('Close by asking the audience which term they would challenge. For validation, a future study should compare the rankings against independent reviewer judgments by market. If the live demo fails, use slides 6 and 7 to show the same comparison.',true)
text(s,'headline','What should the student do next?',68,70,1160,110,38,true,'#FFFFFF','Arial')
text(s,'answer','Show the analysis behind the forecast.',70,218,1140,100,34,true,light)
text(s,'explanation','Describe the SQL queries, explain the baseline and report the forecast error. That gives an employer evidence to assess.',72,340,1070,158,26,false,'#FFFFFF')
text(s,'closing','The score helps a student review a resume. Employers make the hiring decision.',72,575,1100,90,19,false,light)
await fs.writeFile(path.join(docs,'Presenter-notes.md'),'# Kaushal | Presentation notes\n\nPrakhar Mishra · 230137003 · HBTU Kanpur · 14 December 2026\n\nAllow about 8 minutes. Start the app before presenting.\n\n'+notes.map((v,i)=>'## Slide '+(i+1)+'\n\n'+v).join('\n\n'))
await (await PresentationFile.exportPptx(deck)).save('draft2.pptx')
for(const [i,s] of deck.slides.items.entries()){
 const png=await deck.export({slide:s,format:'png',scale:.5})
 await fs.writeFile('slide'+String(i+1).padStart(2,'0')+'.png',new Uint8Array(await png.arrayBuffer()))
}

