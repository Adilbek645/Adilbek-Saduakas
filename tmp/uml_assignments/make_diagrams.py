from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent
OUT = ROOT / 'figures'
OUT.mkdir(exist_ok=True)
S = 2
FONT = 'C:/Windows/Fonts/arial.ttf'
BOLD = 'C:/Windows/Fonts/arialbd.ttf'
INK = '#16202b'
GRAY = '#607080'
PALE = '#f1f4f7'

class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new('RGB', (w*S, h*S), 'white')
        self.d = ImageDraw.Draw(self.im)
    def font(self, size=30, bold=False):
        return ImageFont.truetype(BOLD if bold else FONT, size*S)
    def line(self, pts, width=3, fill=INK, dash=False):
        if not dash:
            self.d.line([(x*S,y*S) for x,y in pts], fill=fill, width=width*S, joint='curve')
            return
        for a,b in zip(pts,pts[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1]
            dist=math.hypot(dx,dy)
            for i in range(0,int(dist),17):
                t0=i/dist; t1=min(i+9,dist)/dist
                self.line([(a[0]+dx*t0,a[1]+dy*t0),(a[0]+dx*t1,a[1]+dy*t1)],width,fill)
    def arrow(self, pts, dash=False, open=False, width=3):
        self.line(pts,width,dash=dash)
        a,b=pts[-2],pts[-1]
        ang=math.atan2(b[1]-a[1],b[0]-a[0]); q=17
        p1=(b[0]-q*math.cos(ang-.45), b[1]-q*math.sin(ang-.45))
        p2=(b[0]-q*math.cos(ang+.45), b[1]-q*math.sin(ang+.45))
        if open:
            self.line([p1,b,p2],width)
        else:
            self.d.polygon([(x*S,y*S) for x,y in [b,p1,p2]],fill=INK)
    def rect(self, box, fill='white', width=3, radius=0):
        b=tuple(v*S for v in box)
        if radius:
            self.d.rounded_rectangle(b,radius*S,fill,INK,width*S)
        else:
            self.d.rectangle(b,fill,INK,width*S)
    def ellipse(self,box,fill='white',width=3):
        self.d.ellipse(tuple(v*S for v in box),fill,INK,width*S)
    def text(self,xy,text,size=30,bold=False,fill=INK,anchor='mm',bg=False):
        font=self.font(size,bold)
        lines=text.split('\n')
        lh=size*1.20
        if anchor=='mm':
            y=xy[1]-(len(lines)-1)*lh/2
            for s in lines:
                if bg:
                    box=self.d.textbbox((xy[0]*S,y*S),s,font=font,anchor='mm')
                    self.d.rectangle((box[0]-5*S,box[1]-3*S,box[2]+5*S,box[3]+3*S),fill='white')
                self.d.text((xy[0]*S,y*S),s,font=font,fill=fill,anchor='mm')
                y+=lh
        else:
            self.d.multiline_text((xy[0]*S,xy[1]*S),text,font=font,fill=fill,anchor=anchor,spacing=int(size*.2*S))
    def action(self,x,y,text,w=430,h=85,size=30):
        self.rect((x-w/2,y-h/2,x+w/2,y+h/2),radius=18)
        self.text((x,y),text,size)
    def decision(self,x,y,text,w=260,h=145,size=28):
        self.d.polygon([(x*S,(y-h/2)*S),((x+w/2)*S,y*S),(x*S,(y+h/2)*S),((x-w/2)*S,y*S)],fill='white',outline=INK,width=3*S)
        self.text((x,y),text,size)
    def merge(self,x,y,r=25):
        self.d.polygon([(x*S,(y-r)*S),((x+r)*S,y*S),(x*S,(y+r)*S),((x-r)*S,y*S)],fill='white',outline=INK,width=3*S)
    def actor(self,x,y,name,size=30):
        self.ellipse((x-23,y-88,x+23,y-42))
        self.line([(x,y-42),(x,y+22)])
        self.line([(x-42,y-15),(x+42,y-15)])
        self.line([(x,y+22),(x-35,y+65)])
        self.line([(x,y+22),(x+35,y+65)])
        self.text((x,y+100),name,size)
    def usecase(self,x,y,text,w=450,h=105,size=30):
        self.ellipse((x-w/2,y-h/2,x+w/2,y+h/2))
        self.text((x,y),text,size)
    def uc_edge(self,a,b,ra,rb):
        dx,dy=b[0]-a[0],b[1]-a[1]
        ta=1/math.sqrt((dx/ra[0])**2+(dy/ra[1])**2)
        tb=1/math.sqrt((dx/rb[0])**2+(dy/rb[1])**2)
        self.arrow([(a[0]+dx*ta,a[1]+dy*ta),(b[0]-dx*tb,b[1]-dy*tb)],dash=True,open=True)
    def initial(self,x,y,r=20):
        self.ellipse((x-r,y-r,x+r,y+r),fill=INK)
    def final(self,x,y,r=25):
        self.ellipse((x-r,y-r,x+r,y+r))
        self.ellipse((x-r+8,y-r+8,x+r-8,y+r-8),fill=INK)
    def bar(self,x1,x2,y):
        self.rect((x1,y-7,x2,y+7),fill=INK,width=1)
    def save(self,name):
        self.im.save(OUT/name)

def mockup():
    c=Canvas(1500,1130)
    c.rect((25,25,1475,1105),radius=16)
    c.rect((26,26,1474,155),fill=PALE,width=1)
    c.text((80,78),'Учебный план',48,True,anchor='lt')
    c.text((1430,95),'Профиль',30,anchor='rm')
    for x,label,active in [(220,'Сегодня',True),(640,'Расписание',False),(1090,'Прогресс',False)]:
        c.rect((x-175,185,x+175,260),fill=PALE if active else 'white',radius=12)
        c.text((x,223),label,32,bold=active)
    c.text((80,310),'План на сегодня',38,True,anchor='lt')
    c.text((80,375),'Предмет',29,anchor='lt')
    c.rect((80,420,680,495),radius=10)
    c.text((110,457),'Информатика',32,anchor='lm')
    c.text((750,375),'Срок выполнения',29,anchor='lt')
    c.rect((750,420,1420,495),radius=10)
    c.text((780,457),'24 ноября 2026   18:00',32,anchor='lm')
    c.text((80,530),'Задание',29,anchor='lt')
    c.rect((80,575,1420,650),radius=10)
    c.text((110,613),'Решить 10 задач по алгоритмам',32,anchor='lm')
    c.rect((80,690,560,770),fill=PALE,radius=12)
    c.text((320,730),'Добавить задание',32,True)
    c.text((80,810),'Ближайшие задания',35,True,anchor='lt')
    for y,txt in [(900,'Математика   Повторить квадратные уравнения'),(995,'Информатика   Решить задачи по алгоритмам')]:
        c.rect((80,y-23,126,y+23),radius=4)
        c.text((160,y),txt,31,anchor='lm')
    c.save('mockup.png')

def farm():
    c=Canvas(1500,1500)
    c.rect((285,35,1465,1460))
    c.text((875,84),'Система сельскохозяйственной фермы',36,True)
    # Associations are drawn before nodes.
    for y in [210,395,580]: c.line([(152,365),(385,y)])
    for y in [770,960]: c.line([(152,845),(385,y)])
    for y in [1230,1390]: c.line([(152,1285),(385,y)])
    c.actor(110,380,'Владелец\nфермы',28)
    c.actor(110,860,'Работник',28)
    c.actor(110,1300,'Ветеринар',28)
    main=[(210,'Зарегистрировать\nживотное'),(395,'Назначить\nработу'),(580,'Просмотреть\nотчёт'),(770,'Просмотреть\nплан работ'),(960,'Зафиксировать\nкормление'),(1230,'Зарегистрировать\nосмотр'),(1390,'Просмотреть\nкарточку животного')]
    for y,t in main:c.usecase(610,y,t,w=450,h=110)
    c.usecase(1165,395,'Проверить занятость\nсотрудника',w=500,h=110)
    c.usecase(1165,960,'Проверить\nнорму корма',w=500,h=110)
    c.usecase(1165,1160,'Сообщить\nоб отклонении',w=500,h=110)
    for y in [395,960]:
        c.arrow([(835,y),(915,y)],dash=True,open=True)
        c.text((875,y-29),'«include»',27,bg=True)
    c.arrow([(990,1121),(785,1000)],dash=True,open=True)
    c.text((889,1065),'«extend»',27,bg=True)
    c.save('farm_usecase.png')

def exam():
    c=Canvas(1500,1330)
    c.initial(750,55)
    c.arrow([(750,75),(750,117)])
    c.action(750,160,'Открыть материалы')
    c.arrow([(750,203),(750,245)])
    c.merge(750,270)
    c.arrow([(750,295),(750,333)])
    c.bar(350,1150,340)
    c.arrow([(400,347),(400,407)])
    c.arrow([(1100,347),(1100,407)])
    c.action(400,450,'Читать конспект',w=480)
    c.action(1100,450,'Составлять карточки\nавтоматически',w=500,h=96)
    c.arrow([(400,493),(400,553)])
    c.arrow([(1100,498),(1100,553)])
    c.bar(350,1150,560)
    c.arrow([(750,567),(750,617)])
    c.action(750,660,'Повторить темы\nпо конспекту и карточкам',w=550,h=96)
    c.arrow([(750,708),(750,757)])
    c.action(750,800,'Пройти тест')
    c.arrow([(750,843),(750,905)])
    c.decision(750,980,'Тест\nсдан?',w=230,h=150,size=30)
    c.arrow([(635,980),(465,980)])
    c.text((550,950),'[Нет]',30,bg=True)
    c.action(250,980,'Разобрать\nошибки',w=430,h=100)
    c.arrow([(250,930),(250,880),(80,880),(80,270),(725,270)])
    c.text((438,238),'Повторная подготовка',28)
    c.arrow([(750,1055),(750,1122)])
    c.text((805,1090),'[Да]',30,bg=True)
    c.action(750,1165,'Сохранить результат',w=500)
    c.arrow([(750,1208),(750,1255)])
    c.final(750,1280)
    c.text((1245,350),'Fork',25,fill=GRAY)
    c.text((1245,570),'Join',25,fill=GRAY)
    c.save('exam_activity.png')

def online():
    c=Canvas(1500,1600)
    c.rect((285,35,1465,1575))
    c.text((875,82),'Система онлайн обучения',37,True)
    # Three user roles; included use cases stay inside the system boundary.
    for y in [205,365,525,685,900]:c.line([(152,535),(385,y)])
    for y in [1150,1320]:c.line([(152,1195),(385,y)])
    c.line([(152,1435),(385,1475)])
    c.actor(110,550,'Ученик',29)
    c.actor(110,1210,'Преподаватель',26)
    c.actor(110,1450,'Администратор',24)
    for y,t in [(205,'Зарегистрировать\nаккаунт'),(365,'Просмотреть\nкурсы'),(525,'Изучить\nматериалы'),(685,'Отправить\nзадание'),(900,'Пройти\nтест'),(1150,'Опубликовать\nматериалы'),(1320,'Оценить\nзадание')]:
        c.usecase(610,y,t,w=450,h=100)
    c.usecase(610,1475,'Управлять\nаккаунтами',w=450,h=100)
    c.usecase(1160,785,'Проверить\nответы',w=490,h=100)
    c.usecase(1160,975,'Сформировать\nрезультат',w=490,h=100)
    c.usecase(1160,1180,'Просмотреть\nразбор ошибок',w=490,h=100)
    c.uc_edge((610,900),(1160,785),(225,50),(245,50))
    c.text((871,815),'«include»',27,bg=True)
    c.uc_edge((610,900),(1160,975),(225,50),(245,50))
    c.text((872,960),'«include»',27,bg=True)
    c.uc_edge((1160,1180),(610,900),(245,50),(225,50))
    c.text((835,1081),'«extend»',27,bg=True)
    c.save('online_usecase.png')

def sequence():
    c=Canvas(1500,1450)
    xs=[230,780,1310]
    c.actor(230,120,'Эмоции',31)
    for x,label in [(780,'Пульт'),(1310,'Райли')]:
        c.rect((x-120,60,x+120,155))
        c.text((x,108),label,33,True)
    for i,x in enumerate(xs):c.line([(x,240 if i==0 else 155),(x,1415)],dash=True,width=2,fill=GRAY)
    # Combined fragment for the repeated support attempt.
    c.rect((50,245,1450,1375),fill=None,width=2)
    c.rect((50,245,170,292),fill=PALE,width=2)
    c.text((110,270),'loop',28,True)
    c.text((260,270),'[пока Райли расстроена]',29,anchor='lm',bg=True)
    c.rect((770,355,790,1338),fill=PALE,width=2)
    c.rect((1300,635,1320,730),fill=PALE,width=2)
    def msg(a,b,y,label,num,ret=False):
        x1=xs[a]+((10 if b>a else -10) if a in [1,2] else 0)
        x2=xs[b]+((-10 if a<b else 10) if b in [1,2] else 0)
        c.arrow([(x1,y),(x2,y)],dash=ret,open=ret)
        c.text(((x1+x2)/2,y-28),f'{num}  {label}',30,bg=True)
    msg(0,1,355,'Передать команду поддержки',1)
    c.rect((105,405,900,558),fill=None,width=2)
    c.rect((105,405,205,452),fill=PALE,width=2)
    c.text((155,429),'opt',28,True)
    c.text((235,429),'[есть приятное воспоминание]',27,anchor='lm',bg=True)
    msg(0,1,515,'Активировать воспоминание',2)
    msg(1,2,635,'Вызвать выбранную реакцию',3)
    msg(2,1,730,'Вернуть текущее состояние',4,True)
    msg(1,0,825,'Сообщить состояние Райли',5,True)
    c.rect((105,875,960,1338),fill=None,width=2)
    c.rect((105,875,205,922),fill=PALE,width=2)
    c.text((155,899),'alt',28,True)
    c.text((245,900),'[Райли спокойна]',28,anchor='lm',bg=True)
    msg(0,1,982,'Зафиксировать спокойную реакцию',6)
    msg(1,0,1070,'Подтвердить настройку',7,True)
    c.line([(105,1115),(960,1115)],dash=True,width=2)
    c.text((245,1145),'[Райли расстроена]',28,anchor='lm',bg=True)
    msg(0,1,1210,'Выбрать другой способ поддержки',8)
    msg(1,0,1300,'Подтвердить готовность к повтору',9,True)
    c.save('insideout_sequence.png')

def swimlanes():
    c=Canvas(1500,1900)
    for x in [15,500,1000,1485]:c.line([(x,15),(x,1885)],width=2)
    c.line([(15,15),(1485,15)],width=2)
    c.line([(15,105),(1485,105)],width=2)
    c.line([(15,1885),(1485,1885)],width=2)
    for x,label in [(250,'Водитель'),(750,'Администратор'),(1250,'Мойщик')]:c.text((x,60),label,34,True)
    c.initial(250,150,r=18)
    c.arrow([(250,168),(250,197)])
    c.action(250,240,'Выбрать услугу',w=370,h=86,size=30)
    c.arrow([(250,283),(250,290),(750,290),(750,312)])
    c.merge(750,330,r=18)
    c.arrow([(750,348),(750,377)])
    c.action(750,420,'Проверить очередь',w=390,h=86,size=30)
    c.arrow([(750,463),(750,484)])
    c.decision(750,545,'Есть свободный\nпост?',w=320,h=122,size=28)
    c.arrow([(590,545),(435,545)])
    c.text((512,515),'[Нет]',27,bg=True)
    c.action(250,545,'Подождать\nочереди',w=370,h=90,size=30)
    c.arrow([(250,500),(250,420),(515,420),(515,330),(732,330)])
    c.arrow([(750,606),(750,657)])
    c.text((810,632),'[Да]',27,bg=True)
    c.action(750,700,'Зарегистрировать\nзаказ',w=390,h=86,size=30)
    c.arrow([(750,743),(750,778)])
    c.bar(670,1310,785)
    c.arrow([(750,792),(750,837)])
    c.arrow([(1250,792),(1250,837)])
    c.action(750,880,'Рассчитать\nстоимость',w=390,h=86,size=30)
    c.action(1250,880,'Вымыть\nавтомобиль',w=390,h=86,size=30)
    c.arrow([(750,923),(750,968)])
    c.arrow([(1250,923),(1250,968)])
    c.bar(670,1310,975)
    c.arrow([(750,982),(750,1037)])
    c.action(750,1080,'Выдать счёт',w=390,h=86,size=30)
    c.arrow([(555,1080),(250,1080),(250,1107)])
    c.merge(250,1125,r=18)
    c.arrow([(250,1143),(250,1162)])
    c.action(250,1205,'Оплатить услугу',w=370,h=86,size=30)
    c.arrow([(435,1205),(750,1205),(750,1290)])
    c.decision(750,1355,'Оплата\nпрошла?',w=300,h=130,size=29)
    c.arrow([(600,1355),(435,1355)])
    c.text((520,1324),'[Нет]',27,bg=True)
    c.action(250,1355,'Изменить способ\nоплаты',w=370,h=90,size=29)
    c.arrow([(250,1400),(250,1450),(42,1450),(42,1125),(232,1125)])
    c.arrow([(750,1420),(750,1477)])
    c.text((811,1453),'[Да]',27,bg=True)
    c.action(750,1520,'Подтвердить\nоплату',w=390,h=86,size=30)
    c.arrow([(945,1520),(1250,1520),(1250,1592)])
    c.action(1250,1635,'Передать\nавтомобиль',w=390,h=86,size=30)
    c.arrow([(1250,1678),(1250,1720),(250,1720),(250,1737)])
    c.action(250,1780,'Забрать автомобиль',w=390,h=86,size=29)
    c.arrow([(250,1823),(250,1842)])
    c.final(250,1860,r=18)
    c.save('carwash_swimlanes.png')

if __name__=='__main__':
    mockup();farm();exam();online();sequence();swimlanes()
    print('Generated six figures in',OUT)
