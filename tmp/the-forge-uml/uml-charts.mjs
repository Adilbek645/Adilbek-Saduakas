export function drawActivity(s, h) {
  const {box, txt, line, route, c} = h;
  const edge = {color:c.muted, sw:1.8, arrow:true};
  const action = (x,y,w,text,fill=c.paper) => {
    box(s,x,y,w,44,{fill,stroke:c.line,sw:1.4,kind:'roundRect'});
    txt(s,text,x+7,y,w-14,44,{size:19,color:c.ink,align:'center'});
  };
  const choice = (x,y,w,text) => {
    box(s,x,y,w,58,{fill:c.pale,stroke:c.copper,sw:1.5,kind:'diamond'});
    txt(s,text,x+24,y,w-48,58,{size:18,bold:true,color:c.deep,align:'center'});
  };
  const guard = (text,x,y,width=80) => txt(s,text,x,y,width,25,{size:16,bold:true,color:c.copper});
  const end = (x,y) => {
    box(s,x-10,y-10,20,20,{fill:c.paper,stroke:c.deep,sw:1.8,kind:'ellipse'});
    box(s,x-6,y-6,12,12,{fill:c.deep,stroke:c.deep,sw:1,kind:'ellipse'});
  };

  box(s,72,167,1456,645,{fill:c.paper,stroke:c.line,sw:1.5});
  box(s,72,167,1456,43,{fill:c.pale,stroke:c.line,sw:1.5});
  const headings = [[72,412,'Кузнец'],[484,509,'Браузер'],[993,535,'Сервер Flask и SQLite']];
  for (const [x,w,text] of headings) {
    txt(s,text,x,167,w,43,{size:22,bold:true,color:c.deep,align:'center'});
  }
  for (const x of [484,993]) line(s,x,168,x,810,{color:c.line,sw:1.4});

  line(s,280,237,280,247,edge);
  line(s,433,269,595,269,edge);
  route(s,[[746,291],[746,306],[458,306],[458,324],[433,324]],edge);
  line(s,280,346,280,354,edge);
  line(s,280,398,280,407,edge);
  line(s,433,429,619,429,edge);
  route(s,[[873,429],[966,429],[966,349],[958,349]],edge);
  route(s,[[749,349],[463,349],[463,338],[433,338]],edge);
  line(s,746,458,746,474,edge);
  line(s,746,518,746,532,edge);
  line(s,897,554,1052,554,edge);
  line(s,1257,576,1257,594,edge);
  line(s,1116,623,897,623,edge);
  line(s,746,645,746,664,edge);
  line(s,1257,652,1257,670,edge);
  line(s,1257,714,1257,728,edge);
  line(s,1052,750,897,750,edge);
  line(s,746,772,746,788,edge);

  box(s,271,219,18,18,{fill:c.deep,stroke:c.deep,sw:1,kind:'ellipse'});
  action(127,247,306,'Открыть кузню');
  action(595,247,302,'Показать доступные материалы');
  action(127,302,306,'Выбрать или заменить детали');
  action(127,354,306,'При желании ввести имя');
  action(127,407,306,'Нажать «Выковать»');
  choice(619,400,254,'Три детали выбраны?');
  action(749,327,209,'Попросить выбрать\nвсе три детали',c.pale);
  guard('[нет]',879,398,69);
  guard('[да]',761,450,63);
  action(595,474,302,'Запустить анимацию и\nсгенерировать балл');
  action(595,532,302,'Отправить детали, балл и имя\n(пустое имя заменить)');
  action(1052,532,410,'Проверить балл, сессию,\nналичие деталей и уровень кузни');
  choice(1116,594,282,'Проверки пройдены?');
  guard('[нет]',1009,592,69);
  guard('[да]',1272,645,62);
  action(595,601,302,'Показать ошибку',c.pale);
  end(746,675);
  action(1052,670,410,'Рассчитать цену и урон');
  action(1052,728,410,'Списать детали и сохранить меч',c.sage);
  action(595,728,302,'Показать качество и цену,\nзаново открыть кузню',c.sage);
  end(746,798);
}

export function drawSequence(s, h) {
  const {box, txt, line, route, c} = h;
  const x = {player:246, web:604, flask:978, db:1350};
  const stroke = {color:c.muted, sw:1.45};
  const titleHeight = 21;
  const frame = (left,top,width,height,kind,guard) => {
    box(s,left,top,width,height,{fill:'none',stroke:c.line,sw:1.35});
    box(s,left,top,58,titleHeight,{fill:c.pale,stroke:c.line,sw:1.15});
    txt(s,kind,left,top,58,titleHeight,{size:16,bold:true,color:c.deep,align:'center'});
    txt(s,guard,left+68,top,470,titleHeight,{size:16,bold:true,color:c.copper});
  };
  const separator = (left,right,y,guard) => {
    line(s,left,y,right,y,{color:c.line,sw:1.3,dash:true});
    txt(s,guard,left+68,y,510,23,{size:16,bold:true,color:c.copper});
  };
  const message = (from,to,y,text,reply=false,{fromOffset=0,toOffset=0}={}) => {
    const start=x[from]+fromOffset, finish=x[to]+toOffset;
    const left=Math.min(start,finish), width=Math.abs(finish-start);
    line(s,start,y,finish,y,{...stroke,dash:reply,arrow:true,open:reply});
    txt(s,text,left+4,y-22,width-8,21,{size:17,color:c.ink,align:'center'});
  };
  const activate = (k,y0,y1) => box(s,x[k]-5,y0,10,y1-y0,{fill:c.sage,stroke:c.sageInk,sw:1});

  for (const [k, name] of Object.entries({player:'Кузнец',web:'Браузер',flask:'Flask',db:'SQLite'})) {
    const cx=x[k];
    box(s,cx-104,167,208,39,{fill:c.deep,stroke:c.deep,sw:1});
    txt(s,name,cx-104,167,208,39,{size:22,bold:true,color:c.paper,align:'center'});
    line(s,cx,207,cx,812,{color:c.line,sw:1.2,dash:true});
  }

  frame(111,262,585,64,'loop','[для каждой выбранной детали]');
  frame(111,333,585,57,'opt','[у меча будет своё имя]');
  frame(94,422,1404,389,'alt','[есть пустой слот]');
  separator(94,1498,472,'[выбраны лезвие, гарда и рукоять]');
  frame(112,592,1368,212,'alt','[проверки пройдены]');
  separator(112,1480,724,'[проверка не пройдена]');

  activate('flask',535,776);
  activate('db',557,581);
  activate('db',631,655);

  message('player','web',231,'Открыть кузню');
  message('web','player',254,'Показать доступные материалы',true);
  message('player','web',305,'Выбрать материал из инвентаря');
  message('web','player',325,'Заполнить соответствующий слот',true);
  message('player','web',382,'Ввести имя клинка');
  message('player','web',412,'Нажать «Выковать»');
  message('web','player',466,'Попросить выбрать все три детали',true);
  route(s,[[604,497],[675,497],[675,510],[604,510]],{...stroke,arrow:true});
  txt(s,'Анимация, случайный балл\nи имя по умолчанию при пустом поле',280,494,310,39,{size:16,color:c.muted,align:'right'});
  message('web','flask',535,'POST /forge_sword: детали, имя, балл',false,{toOffset:-5});
  message('flask','db',557,'Запросить остатки, уровень и цены',false,{fromOffset:5,toOffset:-5});
  message('db','flask',581,'Остатки и параметры материалов',true,{fromOffset:-5,toOffset:5});
  message('flask','db',631,'Списать детали, записать меч, commit',false,{fromOffset:5,toOffset:-5});
  message('db','flask',655,'Идентификатор меча',true,{fromOffset:-5,toOffset:5});
  message('flask','web',686,'JSON: success, sword_id, price',true,{fromOffset:-5});
  message('web','player',713,'Показать качество и цену',true);
  message('flask','web',776,'JSON: success=false, error',true,{fromOffset:-5});
  message('web','player',798,'Показать ошибку',true);
}
