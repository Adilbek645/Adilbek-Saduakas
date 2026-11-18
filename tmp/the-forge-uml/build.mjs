const runtime="C:\\Program Files\\WindowsApps\\OpenAI.CodexPrimaryRuntime.v26-1112-737-0_26.1112.737.0_x64__3k8sg7r9htsxt\\dependencies";
const skill="C:\\Users\\baber\\.codex\\plugins\\cache\\openai-primary-runtime\\presentations\\26.1112.11217\\skills\\presentations";
const repo="D:\\docker_proj\\Docker_Project";

import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { createRequire } from 'node:module';
import { drawActivity, drawSequence } from './uml-charts.mjs';

const tmp=path.dirname(fileURLToPath(import.meta.url));
const workspace=path.resolve(tmp,'..','..');
const outDir=path.join(workspace,'The Forge UML');
const req=createRequire(path.join(runtime,'node','workspace.cjs'));
const {Presentation,PresentationFile}=await import(pathToFileURL(req.resolve('@oai/artifact-tool')).href);
const artifactRequire=createRequire(req.resolve('@oai/artifact-tool'));
const {Canvas,loadImage}=artifactRequire('skia-canvas');
process.env.RUNTIME_NODE_MODULES=path.join(runtime,'node','node_modules');
const p=Presentation.create({slideSize:{width:1600,height:900}});
const c={ink:'#211b17',muted:'#67584e',bg:'#f5eee3',paper:'#fffaf3',line:'#c9b9a8',
  copper:'#9a472b',deep:'#34251e',pale:'#f0d7c4',sage:'#dce6dc',sageInk:'#365245'};
const noLine={fill:'none',style:'solid',width:0};
const fontFamily='Arial';
function box(s,x,y,w,h,{fill='none',stroke='none',sw=1,kind='rect'}={}) {
  return s.shapes.add({geometry:kind,position:{left:x,top:y,width:w,height:h},fill,
    line:stroke==='none'?noLine:{fill:stroke,width:sw,style:'solid'}});
}
function txt(s,text,x,y,w,h,{size=28,bold=false,color=c.ink,align='left',font=fontFamily,valign='middle',fill='none',wrap='none'}={}) {
  const sh=box(s,x,y,w,h,{fill,kind:'textbox'});
  sh.text=text;
  sh.text.style={typeface:font,fontSize:size,bold,color,alignment:align,verticalAlignment:valign,insets:0,wrap,autoFit:'none'};
  return sh;
}
function route(s,pts,{color=c.ink,sw=2,dash=false,arrow=false,open=false}={}) {
  function shape(points,filled=false) {
    const xs=points.map(v=>v[0]),ys=points.map(v=>v[1]);
    const x=Math.min(...xs),y=Math.min(...ys);
    const w=Math.max(1,Math.max(...xs)-x),h=Math.max(1,Math.max(...ys)-y);
    const commands=points.map(([px,py],i)=>({[i?'lineTo':'moveTo']:{x:px-x,y:py-y}}));
    if(filled) commands.push({close:{}});
    s.shapes.add({geometry:'custom',position:{left:x,top:y,width:w,height:h},
      fill:filled?color:'none',line:filled?noLine:{fill:color,width:sw,style:dash&&points===pts?'dashed':'solid'},
      customPaths:[{width:w,height:h,commands}]});
  }
  shape(pts);
  if(arrow){
    const [x,y]=pts.at(-1),[sx,sy]=pts.at(-2),d=Math.hypot(x-sx,y-sy);
    if(!d) return;
    const dx=(x-sx)/d,dy=(y-sy)/d,l=Math.min(11,d*.7),a=Math.min(5.5,l*.6);
    shape([[x-dx*l-dy*a,y-dy*l+dx*a],[x,y],[x-dx*l+dy*a,y-dy*l-dx*a]],!open);
  }
}
function line(s,x1,y1,x2,y2,o={}) {route(s,[[x1,y1],[x2,y2]],o);}
const h={box,txt,line,route,c};
function page(title,sub='',footer=''){
  const s=p.slides.add();s.background.fill=c.bg;
  txt(s,title,72,38,1456,67,{size:53,bold:true});
  if(sub) txt(s,sub,74,113,1450,34,{size:24,color:c.muted});
  line(s,72,833,1528,833,{color:c.line,sw:1.2});
  if(footer) txt(s,footer,74,843,1340,32,{size:19,color:c.muted});
  txt(s,String(p.slides.items.length).padStart(2,'0'),1450,843,78,32,{size:20,align:'right',color:c.copper,bold:true});
  return s;
}
function notes(s,body,sources){s.speakerNotes.text=body+'\n\nИсточники\n'+sources.join('\n');}
function sect(s,title,body,x,y,w){
  txt(s,title,x,y,w,47,{size:32,bold:true,color:c.copper});
  txt(s,body,x,y+57,w,150,{size:29,valign:'top',wrap:'square'});
}
function rows(s,entries,{y=190,step=126,x=75,w=1450,split=440,fs=26}={}){
  entries.forEach(([label,body],i)=>{
    const top=y+i*step;
    line(s,x,top,x+w,top,{color:c.line,sw:1.25});
    txt(s,label,x+3,top+7,split-30,step-13,{size:fs+2,bold:true,color:c.copper,wrap:'square'});
    txt(s,body,x+split,top+7,w-split-12,step-13,{size:fs,wrap:'square'});
  });
}
async function img(s,filename,x,y,w,h,alt) {
  const original=await loadImage(filename);
  const canvas=new Canvas(original.width*48,original.height*48);
  const ctx=canvas.getContext('2d');
  ctx.imageSmoothingEnabled=false;
  ctx.drawImage(original,0,0,canvas.width,canvas.height);
  const bytes=await canvas.toBuffer('png');
  s.images.add({blob:bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),contentType:'image/png',alt,fit:'contain',
    position:{left:x,top:y,width:w,height:h}});
}
const practical='Практическая работа. Комплексное UML-моделирование информационной системы.pdf';
{
  const s=p.slides.add();s.background.fill=c.deep;
  txt(s,'THE FORGE',77,169,850,130,{size:108,bold:true,color:c.paper});
  txt(s,'Симулятор кузнеца',82,331,730,70,{size:49,color:'#f2c6a8',bold:true});
  txt(s,'Описание проекта и UML-моделирование',84,435,710,92,{size:31,color:c.paper,wrap:'square',valign:'top'});
  for(const [file,x,y,sz,alt] of [
    ['blade_bronze.png',930,126,450,'Бронзовое лезвие'],['guard_bronze.png',966,532,193,'Бронзовая гарда'],['handle_oak.png',1235,534,193,'Дубовая рукоять'],
  ]) await img(s,path.join(repo,'static','images','materials',file),x,y,sz,sz,alt);
  notes(s,'The Forge — браузерная игра о развитии собственной кузницы.',[
    'The Forge (1) (1) (1).pptx, слайд 1.',
    'Оригинальные спрайты материалов: static/images/materials.',
    'Образец структуры защиты: «UML схемы и пример проекта.pdf», слайды 9–22.',
    practical+', с. 1–6.',
  ]);
}
{
  const s=page('Идея и цель проекта','Игрок развивает кузницу за счёт изготовления и продажи мечей.');
  sect(s,'Цель','Создать браузерную игру, в которой выбор материалов и уровень кузницы влияют на цену и урон меча.',75,196,663);
  sect(s,'Ожидаемый результат','Игрок проходит путь от регистрации до первой продажи или сдачи меча гильдии. Прогресс сохраняется в SQLite.',75,455,665);
  line(s,784,195,784,752,{color:c.line});
  txt(s,'Задачи проекта',841,196,665,46,{size:32,bold:true,color:c.copper});
  const tasks=['Хранить учётные записи и прогресс','Организовать покупку и учёт материалов','Рассчитывать параметры меча при ковке','Начислять награды за сдачу и продажу меча','Открывать материалы по мере улучшения кузницы'];
  tasks.forEach((t,i)=>{
    const y=263+i*88;
    txt(s,String(i+1).padStart(2,'0'),842,y,60,50,{size:24,bold:true,color:c.copper});
    txt(s,t,906,y,602,61,{size:26,wrap:'square'});
    line(s,841,y+67,1516,y+67,{color:c.line,sw:1});
  });
  notes(s,'Цель формулируется по существующим возможностям игры.', ['app.py:22–89, 183–219, 246–320, 370–463, 500–529, 568–645.']);
}
{
  const s=page('Роли и игровой цикл','Гость регистрируется или входит. Авторизованный игрок получает доступ к кузнице и игровым разделам.');
  rows(s,[
    ['01  Получить материалы','Купить детали в магазине или получить материал в экспедиции гильдии.'],
    ['02  Выковать меч','Выбрать лезвие, гарду и рукоять. Параметры меча зависят от материалов, качества и уровня кузницы.'],
    ['03  Получить награду','Сдать меч гильдии за золото и репутацию либо продать системе через аукцион за золото.'],
    ['04  Улучшить кузницу','Потратить золото на следующий уровень и получить доступ к новым материалам.']
  ],{step:146,split:510,fs:28});
  notes(s,'После регистрации игрок получает 1000 золотых, первый уровень кузницы и нулевую репутацию. Гильдия начисляет округлённые вниз 80% цены меча золотом и 10% репутацией. Аукцион рассчитывает цену продажи с множителем от 0,5 до 2,2.',[
    'app.py:23–36, 200–219, 370–463, 500–529, 613–645; templates/forgery.html:10–17.',
  ]);
}
{
  const s=page('Функциональные требования','Возможности системы по текущим маршрутам приложения.');
  const data=[
    ['FR-01','Аккаунт','Регистрация, вход и выход.'],
    ['FR-02','Ресурсы','Покупка материалов за золото и просмотр остатков.'],
    ['FR-03','Ковка','Проверка трёх деталей, остатков и уровня кузницы.'],
    ['FR-04','Готовый меч','Расчёт цены и урона, списание деталей и запись меча.'],
    ['FR-05','Сдача и продажа','Награда за меч в гильдии или продажа через аукцион.'],
    ['FR-06','Экспедиции','Получение материала при достаточном запасе золота и нужной репутации.'],
    ['FR-07','Развитие кузницы','Покупка следующего уровня за золото.'],
  ];
  for(const [t,x,w] of [['Код',91,141],['Функция',244,325],['Поведение системы',582,930]]) txt(s,t,x,177,w,43,{size:24,bold:true,color:c.copper});
  data.forEach(([id,t,d],i)=>{
    const y=231+80*i;line(s,76,y,1524,y,{color:c.line,sw:1.2});
    txt(s,id,91,y+5,140,67,{size:23,bold:true,color:c.copper});
    txt(s,t,244,y+5,324,67,{size:26,bold:true});
    txt(s,d,582,y+5,926,67,{size:24,wrap:'square'});
  });
  notes(s,'Ковка — центральная операция для Activity и Sequence.', ['app.py:183–320, 370–463, 500–645.']);
}
{
  const s=page('Архитектура и нефункциональные требования','Браузерный интерфейс, один процесс Flask и локальная база SQLite.');
  for(const [x,t,d] of [[75,'Браузер','HTML, CSS, JavaScript'],[605,'Сервер Flask','Маршруты, Jinja, логика игры'],[1135,'SQLite','Файл data/Forgery.db']]){
    box(s,x,198,389,154,{fill:c.paper,stroke:c.line,sw:2,kind:'roundRect'});
    txt(s,t,x+16,220,357,49,{size:34,bold:true,align:'center'});
    txt(s,d,x+16,275,357,48,{size:22,align:'center'});
  }
  line(s,464,274,604,274,{arrow:true,color:c.copper,sw:2.3});
  line(s,994,274,1134,274,{arrow:true,color:c.copper,sw:2.3});
  txt(s,'HTTP',477,232,111,27,{size:21,align:'center',color:c.copper});
  txt(s,'SQL',1008,232,111,27,{size:21,align:'center',color:c.copper});
  rows(s,[
    ['Развёртывание','Приложение запускается из образа Python 3.12 и слушает порт 5005.'],
    ['Хранение прогресса','База сохраняет золото, репутацию, уровень кузницы, материалы и мечи между игровыми сессиями.'],
    ['Целостность ковки','Приложение фиксирует списание деталей и запись меча одной транзакцией.'],
  ],{y:427,step:118,fs:26});
  notes(s,'Dockerfile описывает один контейнер. SQLite работает как файл внутри приложения. Для сохранения базы при пересоздании контейнера нужно отдельно подключить постоянное хранилище к каталогу данных.',[
    'Dockerfile:1–5; requirements.txt; app.py:1–20, 304–320, 649–660; static/forgery.js:89–117.',
  ]);
}
{
  const s=page('UML-диаграмма вариантов использования','Гость и игрок взаимодействуют с The Forge до и после входа.',
    '«include» — обязательная проверка. «extend» — действие, которое игрок выполняет по желанию.');
  box(s,314,170,1213,638,{fill:c.paper,stroke:c.ink,sw:2});
  txt(s,'The Forge',344,181,450,42,{size:25,bold:true,color:c.copper});
  const cases=['Зарегистрироваться','Войти','Купить материалы','Посмотреть инвентарь','Выковать меч','Сдать меч гильдии',
    'Продать меч на аукционе','Отправиться в экспедицию','Улучшить кузницу'];
  const x=427,w=440,hh=49;
  const ys=cases.map((_,i)=>227+i*62);
  function actor(cx,cy,label){
    box(s,cx-15,cy-57,30,30,{kind:'ellipse',stroke:c.ink,sw:2.5});
    line(s,cx,cy-27,cx,cy+23,{sw:2.5});line(s,cx-31,cy-8,cx+31,cy-8,{sw:2.5});
    line(s,cx,cy+22,cx-23,cy+52,{sw:2.5});line(s,cx,cy+22,cx+23,cy+52,{sw:2.5});
    txt(s,label,cx-105,cy+60,210,40,{size:24,bold:true,align:'center'});
  }
  ys.forEach((y,i)=>line(s,197,i<2?269:557,x,y+hh/2,{color:c.muted,sw:1.55}));
  cases.forEach((t,i)=>{
    box(s,x,ys[i],w,hh,{kind:'ellipse',fill:i===4?c.pale:c.bg,stroke:i===4?c.copper:c.line,sw:i===4?2.5:1.7});
    txt(s,t,x+13,ys[i],w-26,hh,{size:22,bold:i===4,align:'center'});
  });
  actor(166,277,'Гость');actor(166,565,'Игрок');
  const y=ys[4]+hh/2,tx=1084,tw=366;
  box(s,tx,y-102,tw,62,{kind:'ellipse',fill:c.sage,stroke:c.sageInk,sw:1.6});
  txt(s,'Проверить запасы\nи уровень кузницы',tx+18,y-102,tw-36,62,{size:21,align:'center'});
  box(s,tx,y+46,tw,62,{kind:'ellipse',fill:c.bg,stroke:c.line,sw:1.6});
  txt(s,'Задать имя меча',tx+18,y+46,tw-36,62,{size:22,align:'center'});
  route(s,[[x+w,y],[935,y],[935,y-71],[tx,y-71]],{color:c.sageInk,dash:true,arrow:true,open:true,sw:2});
  route(s,[[tx,y+77],[978,y+77],[978,y+13],[x+w-34,y+13]],{color:c.copper,dash:true,arrow:true,open:true,sw:2});
  txt(s,'«include»',946,y-105,130,27,{size:18,color:c.sageInk});
  txt(s,'«extend»',987,y+86,110,27,{size:18,color:c.copper});
  txt(s,'[игрок вводит имя]',tx,y+120,tw,32,{size:18,color:c.muted,align:'center'});
  notes(s,'Игроком называется пользователь с активной сессией. Ввод имени расширяет ковку. Когда поле пустое, браузер отправляет «Безымянный Клинок».',[
    'app.py:183–320, 370–463, 500–645; static/forgery.js:89–102.',practical+', с. 1–3.',
  ]);
}
{
  const s=page('UML-диаграмма деятельности','Ковка меча. Игрок уже вошёл в систему.',
    'Если слоты пусты, игрок возвращается к выбору деталей. Ошибка сервера завершает текущую попытку.');
  drawActivity(s,h);
  notes(s,'Дорожки показывают действия игрока, браузера и сервера. Можно повторно выбрать материал и запустить новую попытку после сообщения об ошибке. Данные меняются после успешных проверок.',[
    'templates/forgery.html; static/forgery.js:15–117; app.py:246–320.',practical+', с. 1, 3–4.',
  ]);
}
{
  const s=page('UML-диаграмма последовательности','Ковка меча. Сообщения между игроком, браузером, Flask и SQLite.',
    'loop — выбор деталей, opt — необязательное имя, alt — результат проверки перед записью.');
  drawSequence(s,h);
  notes(s,'Браузер случайно определяет балл качества от 15 до 100. Flask читает остатки, уровень кузницы и свойства материалов. При успехе браузер получает ID и цену меча, а затем снова открывает кузницу.',[
    'static/forgery.js:15–117; app.py:246–320.',practical+', с. 1, 5–6.',
  ]);
}
{
  const s=page('Модель данных','Пять таблиц SQLite хранят прогресс, материалы и мечи.',
    'Сплошная линия — внешний ключ. Пунктир — сопоставление по названию и категории в запросах.');
  const specs=[
    ['users',75,192,370,['PK id','username, password','gold, guild_reputation, forge_level']],
    ['inventory',588,192,385,['PK id / FK user_id','material_name, material_category','quantity']],
    ['materials',1138,192,385,['PK id','name, category, rarity','base_price, required_forge_level']],
    ['swords',75,516,370,['PK id / FK creator_id','name, status, названия деталей','final_price, final_damage']],
    ['shop_items',588,516,385,['PK id','material_name, material_category','price, required_forge_level']],
  ];
  for(const [title,x,y,w,fields] of specs){
    box(s,x,y,w,177,{fill:c.paper,stroke:c.line,sw:1.65});box(s,x,y,w,52,{fill:c.deep});
    txt(s,title,x+19,y+1,w-38,50,{size:25,color:c.paper,bold:true});
    fields.forEach((f,i)=>txt(s,f,x+18,y+61+i*33,w-29,31,{size:20}));
  }
  line(s,445,280,588,280,{color:c.muted,sw:2});
  line(s,260,369,260,516,{color:c.muted,sw:2});
  line(s,973,280,1138,280,{color:c.copper,dash:true,sw:2});
  route(s,[[973,604],[1330,604],[1330,369]],{color:c.copper,dash:true,sw:2});
  for(const [v,x,y] of [['1',454,248],['0..*',535,248],['1',270,373],['0..*',269,479]]) txt(s,v,x,y,54,26,{size:20,bold:true});
  txt(s,'Запись о мече хранит названия трёх деталей.\nПри сдаче или продаже система удаляет меч из таблицы swords.',78,731,1416,67,{size:24,color:c.muted});
  notes(s,'Связь users–inventory задана по user_id, а users–swords — по creator_id. В SQL-запросах инвентарь и магазин сопоставляются со справочником materials по имени и категории.',[
    'app.py:23–89, 225–244, 324–353, 370–396, 536–566, 613–645.',
  ]);
}
{
  const s=page('Тестирование игровых сценариев','Проверка маршрутов Flask на отдельной временной базе SQLite.','Сборка и запуск в Docker в эту проверку не входили.');
  rows(s,[
    ['Регистрация и вход','Гость перенаправляется на вход. После регистрации доступны шесть игровых разделов.'],
    ['Ковка меча','После покупки деталей создаётся меч и уменьшаются остатки. При нехватке материала сервер возвращает ошибку.'],
    ['Гильдия и аукцион','Гильдия начисляет золото и репутацию. Аукцион начисляет золото. В обоих случаях запись о мече удаляется.'],
    ['Развитие кузницы','Экспедиция проверяет репутацию. Покупка улучшения повышает уровень кузницы.'],
  ],{y:181,step:151,split:440,fs:28});
  notes(s,'Маршруты проверены через Flask test_client и временную базу. Пример для демонстрации: купить бронзовое лезвие, бронзовую гарду и дубовую рукоять, выковать меч и открыть гильдию или аукцион. В текущем коде сервер ищет цены материалов по имени. Если у двух деталей разных категорий одинаковое название, сервер может взять цену другой детали.',[
    'app.py:183–320, 370–463, 500–645.',
  ]);
}
{
  const s=page('Связь трёх UML-диаграмм','Общий вариант использования — «Выковать меч».');
  rows(s,[
    ['Варианты использования','Игрок запускает ковку. Проверка ресурсов и уровня обязательна, ввод названия — по желанию.'],
    ['Деятельность','Игрок заполняет слоты. Браузер проверяет выбор, Flask проверяет условия и сохраняет меч либо возвращает ошибку.'],
    ['Последовательность','В том же сценарии браузер отправляет запрос, Flask обращается к SQLite и возвращает результат.'],
  ],{y:191,step:143,split:494,fs:28});
  txt(s,'После успешной ковки игрок может сдать меч гильдии или продать его на аукционе.',78,645,1440,120,{size:30,bold:true,wrap:'square'});
  notes(s,'Начальное условие — активная сессия. Цикл выбора завершается, когда игрок заполняет три слота и переходит к ковке. При отказе сервера текущая попытка заканчивается. Игрок может исправить условия и запустить новую попытку.',[
    'static/forgery.js:15–117; app.py:246–320, 370–396, 613–645.',practical+', с. 1, 6.',
  ]);
}
await fs.mkdir(outDir,{recursive:true});
await fs.mkdir(path.join(tmp,'renders'),{recursive:true});
const candidatePath=path.join(tmp,'candidate.pptx');
await (await PresentationFile.exportPptx(p)).save(candidatePath);
for(const [i,s] of p.slides.items.entries()) {
  const png=await p.export({slide:s,format:'png',scale:1});
  await fs.writeFile(path.join(tmp,'renders',String(i+1).padStart(2,'0')+'.png'),new Uint8Array(await png.arrayBuffer()));
}
const {finalizePresentation}=await import(pathToFileURL(path.join(skill,'container_tools','artifact_tool_utils.mjs')).href);
const finalPath=path.join(outDir,process.env.THE_FORGE_OUTPUT||'The Forge — описание и UML.pptx');
const res=await finalizePresentation({
  workspaceDir:workspace,candidatePath,finalPath,pythonExecutable:path.join(runtime,'python','python.exe'),
  integrityValidatorPath:path.join(skill,'container_tools','inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(skill,'container_tools','inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','15240000,8572500','--validate-heading-fit'],
  fontPolicy:{basis:'design',families:[fontFamily]},
  verifyArtifactToolImport:true,receiptPath:path.join(tmp,'validation-'+path.basename(finalPath)+'.json'),
});
console.log(JSON.stringify(res,null,2));

