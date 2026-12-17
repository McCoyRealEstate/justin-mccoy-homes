"""Blocking four-language browser regression; never submits contact requests."""
import argparse
import functools
import http.server
import json
import re
import threading
from pathlib import Path
from xml.etree import ElementTree as ET
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

# Independently reviewed expected UI wording, not imported from the implementation.
LANGS = ['en', 'pt-BR', 'es', 'zh-CN']
ROWS = [["Find a home","Encontre um lar","Encuentre un hogar","找到您心仪的"],["you’ll love.","que você vai amar.","que le encantará.","家。"],["View Homes","Ver imóveis","Ver viviendas","查看住宅"],["Property Details","Detalhes do imóvel","Detalles de la propiedad","房源详情"],["Price on request","Preço sob consulta","Precio a consultar","价格请咨询"],["Homesite","Lote","Lote","地块"],["Browse available homes","Ver imóveis disponíveis","Ver viviendas disponibles","浏览在售住宅"],["Private Tours & Inquiries","Visitas privativas e consultas","Visitas privadas y consultas","专属看房与咨询"],["Choose a date","Escolha uma data","Elija una fecha","选择日期"],["Choose a time","Escolha um horário","Elija una hora","选择时间"],["Request My Tour by Text","Solicitar visita por SMS","Solicitar visita por mensaje de texto","通过短信预约看房"],["Return to Home Search","Voltar à busca de imóveis","Volver a buscar viviendas","返回房源搜索"],["Intelligent Home Finder","Busca inteligente de imóveis","Buscador inteligente de viviendas","智能找房"],["Saved Homes","Imóveis salvos","Viviendas guardadas","已收藏住宅"],["Compare Favorites","Comparar favoritos","Comparar favoritos","比较收藏"],["View Communities","Ver comunidades","Ver comunidades","查看社区"],["Digital Sales Presentation","Apresentação virtual de vendas","Presentación digital de ventas","线上购房介绍"],["Privacy & Cookies","Privacidade e cookies","Privacidad y cookies","隐私与 Cookie"],["Decline All","Recusar todos","Rechazar todo","全部拒绝"],["Allow All","Aceitar todos","Permitir todo","全部允许"],["Get Directions","Como chegar","Cómo llegar","获取路线"],["All-in Monthly Payment","Parcela mensal total","Pago mensual total","每月总付款"],["Community, floor plan, address or homesite","Comunidade, planta, endereço ou lote","Comunidad, plano, dirección o lote","社区、户型、地址或地块"],["Select a date first","Selecione uma data primeiro","Seleccione primero una fecha","请先选择日期"],["Select a date first. All times Eastern.","Selecione uma data primeiro. Todos os horários são do leste dos EUA.","Seleccione primero una fecha. Todos los horarios son del este de EE. UU.","请先选择日期。所有时间均为美国东部时间。"],["Close property details","Fechar detalhes do imóvel","Cerrar detalles de la propiedad","关闭房源详情"],["Contact Justin","Fale com Justin","Contactar a Justin","联系 Justin"],["4 Beds","4 quartos","4 dormitorios","4 卧室"],["3 Baths","3 banheiros","3 baños","3 浴室"],["2,366 Sq Ft","2,366 pés²","2,366 pies²","2,366 平方英尺"],["Homesite #0147","Lote #0147","Lote #0147","地块 #0147"],["Coming Soon","Em breve","Próximamente","即将推出"],["Move-in ready","Pronto para morar","Lista para habitar","可立即入住"],["Under construction","Em construção","En construcción","在建"],["Available Homes","Imóveis disponíveis","Viviendas disponibles","在售住宅"],["Still interested in Sold Out Fixture?","Ainda tem interesse em Sold Out Fixture?","¿Todavía le interesa Sold Out Fixture?","还对 Sold Out Fixture 感兴趣吗？"]]
ROWS += [["Collection","Coleção","Colección","系列"],["HOA & CDD Fees","Taxas de HOA e CDD","Cuotas de HOA y CDD","HOA 与 CDD 费用"],["HOA (monthly)","HOA (mensal)","HOA (mensual)","HOA（月费）"],["CDD (monthly)","CDD (mensal)","CDD (mensual)","CDD（月费）"],["CDD (monthly equivalent)","CDD (equivalente mensal)","CDD (equivalente mensual)","CDD（月均费用）"],["Total estimated monthly HOA & CDD","Total mensal estimado de HOA e CDD","Total mensual estimado de HOA y CDD","HOA 与 CDD 每月预估总额"],["CDD is an annual assessment shown as a monthly equivalent for budgeting, not an additional monthly charge. Confirm homesite-specific fees with Justin.","O CDD é uma contribuição anual apresentada como equivalente mensal para planejamento do orçamento, não uma cobrança mensal adicional. Confirme as taxas específicas do lote com Justin.","El CDD es una contribución anual expresada como equivalente mensual para planificar el presupuesto, no un cargo mensual adicional. Confirme con Justin las cuotas específicas del lote.","CDD 是年度评估费，此处按月折算用于预算，并非额外的月费。请向 Justin 确认具体地块的费用。"],["Estimated collection fees. Confirm homesite-specific amounts with Justin.","Taxas estimadas da coleção. Confirme os valores específicos do lote com Justin.","Cuotas estimadas de la colección. Confirme con Justin los importes específicos del lote.","住宅系列费用估算。请向 Justin 确认具体地块的金额。"],["Contact Justin to confirm","Consulte Justin para confirmar","Consulte a Justin para confirmar","请联系 Justin 确认"],["Inventory verification time unavailable","Horário da verificação indisponível","Hora de verificación no disponible","库存核验时间暂不可用"],["Meadow Pointe McCartney model tour; Waterlin layout, dimensions, finishes and options may differ.","Visita ao modelo McCartney de Meadow Pointe; planta, dimensões, acabamentos e opções em Waterlin podem variar.","Visita al modelo McCartney de Meadow Pointe; la distribución, dimensiones, acabados y opciones de Waterlin pueden variar.","Meadow Pointe 的 McCartney 样板房导览；Waterlin 的布局、尺寸、装修及选项可能不同。"],["Virtual Tour (opens in a new tab)","Visita virtual (abre em nova aba)","Visita virtual (se abre en otra pestaña)","虚拟看房（在新标签页打开）"],["Explore new homes in Groveland, Lake County, and find a community that suits the way you want to live. Browse the guides below to compare floor plans, home features and available homes.","Conheça imóveis novos em Groveland, no condado de Lake, e encontre uma comunidade que combine com seu estilo de vida. Use os guias abaixo para comparar plantas, características e imóveis disponíveis.","Descubra viviendas nuevas en Groveland, en el condado de Lake, y encuentre una comunidad que encaje con su estilo de vida. Consulte las guías para comparar planos, características y viviendas disponibles.","探索莱克县 Groveland 的新房，寻找适合您生活方式的社区。通过下方指南比较户型、房屋配置和在售房源。"],["Find your next home in Clermont, Lake County. Explore the communities below to compare layouts, locations and current listings before deciding which homes you would like to tour.","Encontre seu próximo lar em Clermont, no condado de Lake. Conheça as comunidades abaixo e compare plantas, localização e imóveis disponíveis antes de escolher quais visitar.","Encuentre su próximo hogar en Clermont, en el condado de Lake. Explore las comunidades para comparar distribuciones, ubicaciones y viviendas disponibles antes de decidir cuáles visitar.","在莱克县 Clermont 寻找您的下一个家。浏览下方社区，比较户型、位置和在售房源，选出您想实地参观的住宅。"],["Considering a new home in Minneola? Explore the Lake County communities below to see which floor plans, locations and available homes fit your priorities.","Pensando em morar em Minneola? Conheça as comunidades do condado de Lake abaixo e veja quais plantas, locais e imóveis disponíveis atendem às suas prioridades.","¿Está pensando en comprar una vivienda nueva en Minneola? Explore las comunidades del condado de Lake y compare planos, ubicaciones y viviendas disponibles según sus prioridades.","正在考虑 Minneola 的新房？探索下方莱克县社区，比较户型、位置和在售房源，找到符合您需求的选择。"],["Discover new construction communities in St. Cloud, Osceola County. Explore the neighborhoods below, compare available homes and floor plans, and find the right fit for your lifestyle and budget.","Descubra comunidades de imóveis novos em St. Cloud, no condado de Osceola. Explore os bairros abaixo, compare imóveis disponíveis e plantas e encontre a opção ideal para seu estilo de vida e orçamento.","Descubra comunidades de obra nueva en St. Cloud, en el condado de Osceola. Explore los barrios, compare viviendas disponibles y planos, y encuentre la opción adecuada para su estilo de vida y presupuesto.","探索奥西奥拉县 St. Cloud 的新建住宅社区。浏览下方社区，比较在售房源和户型，找到符合您生活方式和预算的住宅。"],["Explore Davenport's new home communities with your budget, daily routine and space needs in mind. The guides below make it easy to compare locations, floor plans and current listings.","Explore as comunidades de imóveis novos em Davenport considerando seu orçamento, rotina e necessidade de espaço. Os guias abaixo facilitam a comparação de locais, plantas e imóveis disponíveis.","Explore las comunidades de viviendas nuevas de Davenport teniendo en cuenta su presupuesto, rutina y necesidades de espacio. Las guías facilitan comparar ubicaciones, planos y viviendas disponibles.","结合预算、日常生活和空间需求，探索 Davenport 的新房社区。下方指南方便您比较位置、户型和在售房源。"],["Start your new home search in Haines City, Polk County. Browse the communities below to compare available homes, floor plans and the features that matter most to you.","Comece sua busca por imóveis novos em Haines City, no condado de Polk. Conheça as comunidades abaixo para comparar imóveis, plantas e as características mais importantes para você.","Comience su búsqueda de vivienda nueva en Haines City, en el condado de Polk. Explore las comunidades para comparar viviendas, planos y las características que más le importan.","从波尔克县 Haines City 开始您的新房搜索。浏览下方社区，比较房源、户型以及您最重视的配置。"],["Looking for a new home in Kissimmee, Osceola County? Explore the communities below to compare locations, home designs and available listings at your own pace.","Procurando um imóvel novo em Kissimmee, no condado de Osceola? Explore as comunidades abaixo e compare localização, projetos e imóveis disponíveis no seu ritmo.","¿Busca una vivienda nueva en Kissimmee, en el condado de Osceola? Explore las comunidades y compare ubicaciones, diseños y viviendas disponibles a su ritmo.","正在寻找奥西奥拉县 Kissimmee 的新房？浏览下方社区，按自己的节奏比较位置、住宅设计和在售房源。"],["Explore new construction in Eustis, Lake County. Visit the community guides below to learn about the homes and floor plans available as you narrow down your search.","Explore imóveis novos em Eustis, no condado de Lake. Consulte os guias abaixo para conhecer imóveis e plantas disponíveis enquanto refina sua busca.","Explore viviendas de obra nueva en Eustis, en el condado de Lake. Consulte las guías para conocer las viviendas y planos disponibles a medida que refine su búsqueda.","探索莱克县 Eustis 的新建住宅。通过下方社区指南了解在售房源和户型，逐步缩小您的搜索范围。"],["Discover new home options in Dundee, Polk County. Compare the communities below to find a layout, price range and location that work for your next chapter.","Descubra opções de imóveis novos em Dundee, no condado de Polk. Compare as comunidades abaixo para encontrar plantas, faixas de preço e locais que combinem com seus planos.","Descubra opciones de vivienda nueva en Dundee, en el condado de Polk. Compare las comunidades para encontrar una distribución, un rango de precios y una ubicación que se ajusten a sus planes.","探索波尔克县 Dundee 的新房选择。比较下方社区，寻找适合您未来计划的户型、价格范围和位置。"],["Find new home possibilities in Eagle Lake, Polk County. Use the community guides below to explore floor plans, compare current listings and plan your next visit.","Descubra possibilidades de imóveis novos em Eagle Lake, no condado de Polk. Use os guias abaixo para conhecer plantas, comparar imóveis disponíveis e planejar sua próxima visita.","Descubra opciones de vivienda nueva en Eagle Lake, en el condado de Polk. Use las guías para explorar planos, comparar viviendas disponibles y planificar su próxima visita.","探索波尔克县 Eagle Lake 的新房选择。使用下方社区指南了解户型、比较在售房源并安排下一次看房。"],["Explore new homes in Edgewater, Volusia County. Browse the communities below to compare home designs, locations and available listings before planning a tour.","Explore imóveis novos em Edgewater, no condado de Volusia. Conheça as comunidades abaixo para comparar projetos, locais e imóveis disponíveis antes de planejar uma visita.","Explore viviendas nuevas en Edgewater, en el condado de Volusia. Consulte las comunidades para comparar diseños, ubicaciones y viviendas disponibles antes de planificar una visita.","探索沃卢西亚县 Edgewater 的新房。浏览下方社区，比较住宅设计、位置和在售房源，再安排看房。"],["Considering a move to Lake Wales, Polk County? Explore the community guides below to compare available homes and layouts and see which options fit your needs.","Pensando em mudar para Lake Wales, no condado de Polk? Explore os guias abaixo para comparar imóveis disponíveis e plantas e encontrar opções que atendam às suas necessidades.","¿Está pensando en mudarse a Lake Wales, en el condado de Polk? Consulte las guías para comparar viviendas disponibles y distribuciones y encontrar opciones que se adapten a sus necesidades.","正在考虑搬到波尔克县 Lake Wales？浏览下方社区指南，比较在售房源和户型，找到满足您需求的选择。"],["Discover new construction communities in Winter Haven, Polk County. Explore the guides below to compare homes, floor plans and locations that suit your budget and lifestyle.","Descubra comunidades de imóveis novos em Winter Haven, no condado de Polk. Explore os guias abaixo para comparar imóveis, plantas e locais adequados ao seu orçamento e estilo de vida.","Descubra comunidades de obra nueva en Winter Haven, en el condado de Polk. Consulte las guías para comparar viviendas, planos y ubicaciones que se ajusten a su presupuesto y estilo de vida.","探索波尔克县 Winter Haven 的新建住宅社区。通过下方指南比较房源、户型和位置，找到符合您预算和生活方式的选择。"],["Communities in St. Cloud","Comunidades em St. Cloud","Comunidades en St. Cloud","St. Cloud 的社区"]]
ROWS += [["Explore new homes in Fixture City, Florida. Compare the communities below to find a location and floor plan that fit your needs.","Explore imóveis novos em Fixture City, Flórida. Compare as comunidades abaixo para encontrar uma localização e planta que atendam às suas necessidades.","Explore viviendas nuevas en Fixture City, Florida. Compare las comunidades para encontrar una ubicación y distribución que se ajusten a sus necesidades.","探索佛罗里达州 Fixture City 的新房。比较下方社区，寻找适合您需求的位置和户型。"]]

ROWS += [["Please don’t hesitate to contact Justin with any questions or for more information.","Não hesite em entrar em contato com Justin se tiver dúvidas ou quiser mais informações.","No dude en ponerse en contacto con Justin si tiene alguna pregunta o desea más información.","如有任何疑问或需要更多信息，请随时联系 Justin。"]]

ROWS += [["Plan your home search","Planeje sua busca por imóveis","Planifique su búsqueda de vivienda","规划您的购房搜索"],["Review floor plans, construction status and estimated ownership costs before choosing a home to tour.","Analise as plantas, o estágio da obra e os custos estimados de propriedade antes de escolher um imóvel para visitar.","Revise los planos, el estado de la construcción y los costos estimados de propiedad antes de elegir una vivienda para visitar.","选择要参观的住宅之前，请了解户型、施工进度和预计持有成本。"],["Compare nearby communities and ask about future availability.","Compare comunidades próximas e consulte a disponibilidade futura.","Compare comunidades cercanas y consulte la disponibilidad futura.","比较附近社区，并咨询未来的房源供应情况。"],["Floor plan examples:","Exemplos de plantas:","Ejemplos de planos:","户型示例："],["Meet your New Home Consultant","Conheça seu consultor de imóveis novos","Conozca a su asesor de viviendas nuevas","认识您的新房置业顾问"],["Explore nearby new homes with Justin McCoy.","Explore imóveis novos na região com Justin McCoy.","Explore viviendas nuevas cercanas con Justin McCoy.","与 Justin McCoy 一起探索附近的新房。"],["Compare estimated monthly ownership costs and your preferred move-in timing, not just the home price.","Compare os custos mensais estimados de propriedade e o prazo desejado para a mudança, não apenas o preço do imóvel.","Compare los costos mensuales estimados de propiedad y la fecha en que desea mudarse, no solo el precio de la vivienda.","除了房价，还应比较预计每月持有成本和您期望的入住时间。"],["Explore new construction homes at Fixture Community in Fixture City, Florida.","Explore imóveis novos em Fixture Community, em Fixture City, Flórida.","Explore viviendas de obra nueva en Fixture Community, en Fixture City, Florida.","探索佛罗里达州 Fixture City 的 Fixture Community 新建住宅。"],["Looking for alternatives to Fixture Community in Fixture City, Florida?","Busca alternativas a Fixture Community em Fixture City, Flórida?","¿Busca alternativas a Fixture Community en Fixture City, Florida?","正在寻找佛罗里达州 Fixture City 的 Fixture Community 的替代社区吗？"],["Browse new homes in Fixture City","Explore imóveis novos em Fixture City","Explore viviendas nuevas en Fixture City","浏览 Fixture City 的新房"]]

ROWS += [["About Justin McCoy","Sobre Justin McCoy","Acerca de Justin McCoy","关于 Justin McCoy"],["New Home Consultant | Lennar Homes – Orlando Division","Consultor de imóveis novos | Lennar Homes – Divisão de Orlando","Asesor de viviendas nuevas | Lennar Homes – División de Orlando","新房置业顾问 | Lennar Homes 奥兰多分部"],["Guiding You Home","Ajudando você a encontrar seu lar","Guiándote hacia tu hogar","助您找到理想家园"],["Buying a home is a big decision, but the process doesn’t have to be complicated.","Comprar um imóvel é uma grande decisão, mas o processo não precisa ser complicado.","Comprar una vivienda es una gran decisión, pero el proceso no tiene por qué ser complicado.","买房是一项重要决定，但购房过程不必复杂。"],["With over 18 years of experience in sales, hospitality and customer relationships, I’ve built my career around understanding people, earning their trust and helping them make confident decisions.","Com mais de 18 anos de experiência em vendas, hospitalidade e relacionamento com clientes, construí minha carreira buscando entender as pessoas, conquistar sua confiança e ajudá-las a tomar decisões com segurança.","Con más de 18 años de experiencia en ventas, hospitalidad y relaciones con clientes, he construido mi carrera comprendiendo a las personas, ganándome su confianza y ayudándolas a tomar decisiones con seguridad.","我拥有超过 18 年的销售、酒店服务和客户关系经验，始终致力于理解客户需求、赢得信任，并帮助客户自信地做出决定。"],["Today, as a New Home Consultant with Lennar, I help families find the right home throughout Central Florida. My approach is simple: provide accurate information, communicate openly and make the experience as seamless as possible.","Hoje, como consultor de imóveis novos da Lennar, ajudo famílias a encontrar o imóvel certo em toda a região central da Flórida. Minha abordagem é simples: oferecer informações precisas, manter uma comunicação aberta e tornar a experiência o mais tranquila possível.","Hoy, como asesor de viviendas nuevas de Lennar, ayudo a las familias a encontrar el hogar adecuado en Florida Central. Mi enfoque es sencillo: brindar información precisa, comunicarme con transparencia y facilitar el proceso al máximo.","如今，作为 Lennar 的新房置业顾问，我帮助家庭在佛罗里达州中部找到合适的住宅。我的理念很简单：提供准确的信息、坦诚沟通，并尽可能让购房体验顺畅。"],["Whether you’re purchasing your first home, relocating to Florida or looking for more space for your family, I’m here to help.","Seja para comprar seu primeiro imóvel, mudar-se para a Flórida ou encontrar mais espaço para sua família, estou aqui para ajudar.","Ya sea que esté comprando su primera vivienda, mudándose a Florida o buscando más espacio para su familia, estoy aquí para ayudarle.","无论您是首次购房、搬迁至佛罗里达州，还是希望为家人找到更宽敞的住宅，我都乐意为您提供帮助。"],["I can help you compare Lennar communities, floor plans, estimated ownership costs and move-in timing, then arrange a private tour or digital sales presentation.","Posso ajudar você a comparar comunidades da Lennar, plantas, custos estimados de propriedade e prazos de mudança, além de organizar uma visita privativa ou apresentação virtual de vendas.","Puedo ayudarle a comparar comunidades de Lennar, planos, costos estimados de propiedad y plazos de mudanza, y luego coordinar una visita privada o una presentación digital de ventas.","我可以帮助您比较 Lennar 社区、户型、预计持有成本和入住时间，并安排专属看房或线上购房介绍。"],["Explore New Homes by City","Explore imóveis novos por cidade","Explore viviendas nuevas por ciudad","按城市探索新房"],["Browse Lennar Communities","Conheça as comunidades da Lennar","Explore las comunidades de Lennar","浏览 Lennar 社区"]]

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass





ROWS += [["NextGen® Suite - A Home within a Home","Suíte NextGen® - Uma casa dentro de casa","Suite NextGen® - Una casa dentro de otra","NextGen® 套房 - 家中之家"],["The McCartney is a single-story home with a private suite for multigenerational living. The suite has its own entrance, living space, kitchenette, bedroom, bathroom and laundry area.","O McCartney é uma casa térrea com uma suíte privativa para famílias multigeracionais. A suíte tem entrada própria, sala de estar, cozinha compacta, quarto, banheiro e área de lavanderia.","El McCartney es una vivienda de una planta con una suite privada para familias multigeneracionales. La suite cuenta con entrada propia, sala de estar, cocina compacta, dormitorio, baño y zona de lavandería.","McCartney 是一层住宅，设有适合多代同堂的私人套房。套房拥有独立入口、起居空间、小厨房、卧室、浴室和洗衣区。"],["The Steely is a two-story home with a private Next Gen® suite featuring its own entrance, living area, kitchenette, bedroom, bathroom and laundry area.","O Steely é uma casa de dois andares com uma suíte privativa Next Gen® que inclui entrada própria, sala de estar, cozinha compacta, quarto, banheiro e área de lavanderia.","El Steely es una vivienda de dos plantas con una suite privada Next Gen® que incluye entrada propia, sala de estar, cocina compacta, dormitorio, baño y zona de lavandería.","Steely 是两层住宅，设有独立入口、起居空间、小厨房、卧室、浴室和洗衣区的 Next Gen® 私人套房。"],["The Jeter is a single-story home with a private Next Gen® suite, including a separate entrance, living area, kitchenette, bedroom, bathroom and laundry area.","O Jeter é uma casa térrea com uma suíte privativa Next Gen® que inclui entrada separada, sala de estar, cozinha compacta, quarto, banheiro e área de lavanderia.","El Jeter es una vivienda de una planta con una suite privada Next Gen® que incluye entrada independiente, sala de estar, cocina compacta, dormitorio, baño y zona de lavandería.","Jeter 是一层住宅，设有独立入口、起居空间、小厨房、卧室、浴室和洗衣区的 Next Gen® 私人套房。"],["The Freedom is a single-story home with an attached private Next Gen® suite, featuring its own entrance, living room, kitchenette, bedroom and bathroom.","O Freedom é uma casa térrea com uma suíte privativa Next Gen® anexa, com entrada própria, sala de estar, cozinha compacta, quarto e banheiro.","El Freedom es una vivienda de una planta con una suite privada Next Gen® anexa, con entrada propia, sala de estar, cocina compacta, dormitorio y baño.","Freedom 是一层住宅，附设 Next Gen® 私人套房，拥有独立入口、客厅、小厨房、卧室和浴室。"],["The Riviera is a single-story home with an attached private Next Gen® suite that includes its own living room, kitchenette, bedroom and bathroom.","O Riviera é uma casa térrea com uma suíte privativa Next Gen® anexa, com sala de estar, cozinha compacta, quarto e banheiro próprios.","El Riviera es una vivienda de una planta con una suite privada Next Gen® anexa que incluye sala de estar, cocina compacta, dormitorio y baño propios.","Riviera 是一层住宅，附设 Next Gen® 私人套房，拥有独立的客厅、小厨房、卧室和浴室。"],["The Discovery is a single-story home with a private Next Gen® suite featuring its own living room, kitchenette, bedroom and bathroom.","O Discovery é uma casa térrea com uma suíte privativa Next Gen® que inclui sala de estar, cozinha compacta, quarto e banheiro próprios.","El Discovery es una vivienda de una planta con una suite privada Next Gen® que incluye sala de estar, cocina compacta, dormitorio y baño propios.","Discovery 是一层住宅，设有 Next Gen® 私人套房，拥有独立的客厅、小厨房、卧室和浴室。"],["The Independence is a two-story home with an attached private Next Gen® suite, featuring a separate entrance, living area, kitchenette, bedroom and bathroom.","O Independence é uma casa de dois andares com uma suíte privativa Next Gen® anexa, com entrada separada, sala de estar, cozinha compacta, quarto e banheiro.","El Independence es una vivienda de dos plantas con una suite privada Next Gen® anexa, con entrada independiente, sala de estar, cocina compacta, dormitorio y baño.","Independence 是两层住宅，附设 Next Gen® 私人套房，拥有独立入口、起居空间、小厨房、卧室和浴室。"],["Explore by City","Explore por cidade","Explora por ciudad","按城市探索"],["Counties","Condados","Condados","各县"],["Cities","Cidades","Ciudades","城市"],["CENTRAL FLORIDA","FLÓRIDA CENTRAL","FLORIDA CENTRAL","佛罗里达州中部"],["Central Florida Counties","Condados da Flórida Central","Condados de Florida Central","佛罗里达州中部各县"],["Lake County","Condado de Lake","Condado de Lake","莱克县"],["Polk County","Condado de Polk","Condado de Polk","波尔克县"],["Osceola County","Condado de Osceola","Condado de Osceola","奥西奥拉县"],["Volusia County","Condado de Volusia","Condado de Volusia","沃卢西亚县"]]

def fixture(page, origin):
    page.route(origin+'/__language_fixture__', lambda route: route.fulfill(
        status=200, content_type='text/html; charset=utf-8', body='<!doctype html><html lang="en"><header></header><main id="fixture"></main><script src="/assets/nextgen-cards.js"></script><script defer src="/assets/jm-language.js"></script><script defer src="/assets/jm-contact.js"></script></html>'))
    page.goto(origin+'/__language_fixture__')
    expect(page.locator('#jm-language')).to_have_value('en')
    assert page.evaluate("performance.getEntriesByName('jm:language:dictionary').length")==0, 'English startup must not build the translation dictionary'
    # Observe only the deliberately inserted subtree, not browser/framework walks.
    probe=page.evaluate("""async () => {
      const host=document.querySelector('#fixture'),node=document.createElement('div');
      node.innerHTML='<p>4 Beds</p><select><option>Coming Soon</option></select>';
      const native=document.createTreeWalker;let scans=0;
      document.createTreeWalker=function(root,...args){
        if(root===node)scans++;
        return native.call(this,root,...args);
      };
      try{
        host.append(node);
        await new Promise(resolve=>setTimeout(resolve,0));
        return {scans,value:node.querySelector('option').getAttribute('value'),label:node.querySelector('p').textContent};
      }finally{document.createTreeWalker=native;node.remove()}
    }""")
    assert probe=={'scans':0,'value':'Coming Soon','label':'4 Beds'},probe
    # A large card render should batch option freezing into one body query,
    # with no per-card selectors or scans for attribute/character-data churn.
    batch=page.evaluate("""async () => {
      const host=document.querySelector('#fixture'),native=Element.prototype.querySelectorAll;
      let body=0,subtree=0;
      Element.prototype.querySelectorAll=function(selector){
        if(selector==='option:not([value])'){if(this===document.body)body++;else subtree++}
        return native.call(this,selector);
      };
      const region=document.createElement('div');
      try{
        host.append(region);
        for(let i=0;i<250;i++){const card=document.createElement('article');card.innerHTML='<p>4 Beds</p><button aria-label="Save to favorites">♡</button>';region.append(card)}
        region.insertAdjacentHTML('beforeend','<select><option>Coming Soon</option></select>');
        await new Promise(r=>setTimeout(r,0));
        const value=region.querySelector('option').getAttribute('value'),initial=body;
        for(const card of region.querySelectorAll('article')){card.querySelector('p').firstChild.data='3 Beds';card.querySelector('button').setAttribute('aria-label','Saved')}
        await new Promise(r=>setTimeout(r,0));
        return {body,initial,subtree,value};
      }finally{Element.prototype.querySelectorAll=native;region.remove()}
    }""")
    assert batch=={'body':1,'initial':1,'subtree':0,'value':'Coming Soon'},batch
    page.evaluate("""() => {
      const wrapper=document.createElement('div');wrapper.id='nextgen-fixture';
      wrapper.innerHTML=['McCartney','Steely','Jeter','Freedom','Riviera','Discovery','Independence','Hendrix','McCartney II'].map(window.jmNextGenCard).join('');
      document.querySelector('#fixture').append(wrapper)
    }""")
    disclosures=page.locator('#nextgen-fixture details')
    expect(disclosures).to_have_count(7)
    expect(disclosures.first.locator('p')).not_to_be_visible()
    disclosures.first.locator('summary').click()
    expect(disclosures.first.locator('p')).to_be_visible()
    disclosures.first.locator('summary').click()
    expect(disclosures.first.locator('p')).not_to_be_visible()
    page.locator('#jm-language').select_option('es')
    expect(disclosures.first.locator('summary')).to_have_text('Suite NextGen® - Una casa dentro de otra')
    page.locator('#jm-language').select_option('en')
    expect(disclosures.first.locator('summary')).to_have_text('NextGen® Suite - A Home within a Home')
    page.locator('#nextgen-fixture').evaluate('el=>el.remove()')
    page.evaluate("""rows => {
      const host=document.querySelector('#fixture');
      for(const [i,row] of rows.entries()) {
        const p=document.createElement('p');p.id='label-'+i;p.textContent=row[0];host.append(p);
      }
      host.insertAdjacentHTML('beforeend','<select id="filter"><option value="S">Coming Soon</option></select><input id="query" placeholder="Community, floor plan, address or homesite"><article data-homesite="0147"><strong id="price">$437,490</strong><span id="plan">McCartney</span><span id="address">123 Fixture Lane</span></article><a id="sms" href="sms:+14075725398?body=Fixture%20property">Contact Justin</a>');
    }""", ROWS)
    for i in [0,1,2,3,0,2,1,3,0]:
        lang=LANGS[i]
        page.locator('#jm-language').select_option(lang)
        expect(page.locator('html')).to_have_attribute('lang',lang)
        if i!=0:
            assert page.evaluate("performance.getEntriesByName('jm:language:dictionary').length")==1, 'Build the dictionary once on demand'
        for n,row in enumerate(ROWS):
            expect(page.locator('#label-'+str(n))).to_have_text(row[i])
        expect(page.locator('#filter')).to_have_value('S')
        expect(page.locator('#price')).to_have_text('$437,490')
        expect(page.locator('#plan')).to_have_text('McCartney')
        expect(page.locator('#address')).to_have_text('123 Fixture Lane')
        expect(page.locator('article')).to_have_attribute('data-homesite','0147')
        expect(page.locator('#query')).to_have_attribute('placeholder',ROWS[22][i])
        # Instrument the incremental path after a full locale switch. Dynamic
        # inventory, dialogs and filters must not trigger a whole-body scan.
        page.evaluate("""() => {
          if(!window.originalTreeWalker){
            window.originalTreeWalker=document.createTreeWalker.bind(document);
            document.createTreeWalker=function(root,...args){
              if(root===document.body)window.fullTranslationScans++;
              return window.originalTreeWalker(root,...args);
            };
          }
          window.fullTranslationScans=0;
          document.querySelector('#fixture').insertAdjacentHTML('beforeend','<div id="incremental-test"><p id="changing-label">4 Beds</p><input id="changing-input" placeholder="Community, floor plan, address or homesite"><select id="implicit-filter"><option>Coming Soon</option></select></div>');
        }""")
        expect(page.locator('#changing-label')).to_have_text(next(row[i] for row in ROWS if row[0]=='4 Beds'))
        expect(page.locator('#implicit-filter')).to_have_value('Coming Soon')
        expect(page.locator('#implicit-filter option')).to_have_text(next(row[i] for row in ROWS if row[0]=='Coming Soon'))
        page.evaluate("""() => {
          document.querySelector('#changing-label').firstChild.nodeValue='3 Baths';
          document.querySelector('#changing-input').setAttribute('placeholder','Select a date first');
        }""")
        expect(page.locator('#changing-label')).to_have_text(next(row[i] for row in ROWS if row[0]=='3 Baths'))
        expect(page.locator('#changing-input')).to_have_attribute('placeholder',next(row[i] for row in ROWS if row[0]=='Select a date first'))
        assert page.evaluate("window.fullTranslationScans")==0, 'Dynamic updates must not rescan the entire document'
        page.evaluate("document.querySelector('#incremental-test').remove()")
        # Insert a listing after switching language: observer must translate new inventory.
        page.evaluate("""() => {const old=document.querySelector('#late');if(old)old.remove();const n=document.createElement('p');n.id='late';n.textContent='4 Beds';document.querySelector('#fixture').append(n)}""")
        expect(page.locator('#late')).to_have_text(next(row[i] for row in ROWS if row[0]=='4 Beds'))
        page.locator('#sms').click()
        dialog=page.locator('#jm-contact-choice')
        expect(dialog).to_be_visible()
        href=dialog.locator('a[href^="sms:"]').get_attribute('href')
        from urllib.parse import unquote
        message=unquote(href.split('body=',1)[1])
        preferred=['English','Brazilian Portuguese','Spanish','Mandarin Chinese'][i]
        assert message=='Fixture property Preferred language: '+preferred+'.', message
        dialog.locator('button').click()
    page.locator('#jm-language').select_option('zh-CN')
    page.reload()
    expect(page.locator('#jm-language')).to_have_value('zh-CN')
    expect(page.locator('html')).to_have_attribute('lang','zh-CN')
    page.unroute(origin+'/__language_fixture__')

def routes(root, mode):
    if mode=='fixture':
        return []
    if mode=='refresh':
        return ['/'+str(p.relative_to(root)) for folder in ['areas','communities'] for p in sorted((root/folder).glob('*.html'))]
    urls=[urlsplit(x.text).path for x in ET.parse(root/'sitemap.xml').findall('.//{*}loc')]
    return list(dict.fromkeys(['/']+urls+[x for x in ['/appointments/','/about/','/collections/','/compare/','/realtors/'] if (root/x.strip('/')/'index.html').exists()]))

# Only exact text nodes matching reviewed labels are checked, so proper names and
# addresses are not treated as untranslated text. Numeric status/price identities
# are compared against the English baseline, not hardcoded live inventory.
ROWS += [["Community Overview","Visão geral da comunidade","Información general de la comunidad","社区概况"],["Other Communities in Fixture City","Outras comunidades em Fixture City","Otras comunidades en Fixture City","Fixture City 的其他社区"],["Share Home","Compartilhar imóvel","Compartir vivienda","分享住宅"],["Compare Home","Comparar imóvel","Comparar vivienda","比较住宅"]]

SNAPSHOT = """() => {
  const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  const labels=[];let n;
  while(n=walker.nextNode()) {
    if(!n.parentElement.closest('script,style,svg,#jm-language')) labels.push(n.nodeValue.trim());
  }
  return {labels, cards:[...document.querySelectorAll('article[data-homesite]')].map(x=>[x.dataset.homesite,(x.querySelector('.home-card-top strong')?.textContent||'').match(/\\$[\\d,]+/)?.[0]||''])};
}"""

def inspect_page(page, origin, path):
    response=page.goto(origin+path,wait_until='domcontentloaded')
    assert response and response.ok, path
    selector=page.locator('#jm-language')
    expect(selector).to_have_value('zh-CN')
    selector.select_option('en')
    expect(page.locator('html')).to_have_attribute('lang','en')
    if path=='/about/':
        expect(page.locator('.about-bio h2')).to_have_text('Guiding You Home')
        expect(page.locator('.about-bio p').last).to_have_text("I can help you compare Lennar communities, floor plans, estimated ownership costs and move-in timing, then arrange a private tour or digital sales presentation.")
        expect(page.locator('#about-browse-links')).to_have_count(1)
        assert page.locator('#about-browse-links').evaluate("el=>{const actions=document.querySelector('.about-contact .jm-advisor-actions');return !!actions && !!(actions.compareDocumentPosition(el)&Node.DOCUMENT_POSITION_FOLLOWING) && el.closest('.about-contact')!==null}")
        expect(page.locator('#about-browse-links a').nth(0)).to_have_text('Explore New Homes by City')
        expect(page.locator('#about-browse-links a').nth(1)).to_have_text('Browse Lennar Communities')
        expect(page.locator('#about-browse-links a').nth(0)).to_have_attribute('href','/areas/')
        expect(page.locator('#about-browse-links a').nth(1)).to_have_attribute('href','/communities/')
        assert page.locator('.about-portrait').count()==1
        for link in page.locator('#about-browse-links a').all():
            assert link.bounding_box()['height']>=44
    if path.startswith('/areas/') and path.endswith('.html'):
        city_communities=page.locator('#city-community-seo')
        if city_communities.count():
            expect(city_communities.locator('p')).to_have_count(0)
            assert city_communities.locator('nav.city-links a').count()>0,path
    baseline=page.evaluate(SNAPSHOT)
    context=page.locator('#community-buyer-context')
    initial_context=context.inner_text() if context.count() else None
    premium_retired=page.locator('.retired-hero').count()>0
    retired=page.locator('h1').count()==1 and page.locator('h1').inner_text().strip().lower().startswith('still interested in ')
    actions=page.locator('#community-guide-actions')
    if initial_context is not None:
        expect(context.locator('h2')).to_have_count(0)
        if retired:
            expect(page.get_by_role('heading',name='Explore Nearby Communities',exact=True)).to_have_count(1)
            expect(page.get_by_role('heading',name='Explore your next community',exact=True)).to_have_count(0)
            assert context.locator('p.sub').inner_text().strip(),path
            if premium_retired:
                assert page.locator('#community-results.community-grid .community-item .community-info a').count()>0,path
            else:
                assert page.locator('.community-directory article a[href^="/communities/"]').count()>0,path
        assert context.locator('p.sub').count()==1,path
        invitation=context.locator('.community-contact-invitation')
        expect(invitation).to_have_count(0 if retired else 1)
        if not retired:
            expect(invitation).to_have_text("Please don’t hesitate to contact Justin with any questions or for more information.")
        assert context.locator('nav a').count()==0,path
        expect(actions).to_have_count(1)
        expect(actions.locator('nav a')).to_have_count(2)
        city_button=actions.locator('nav a').first
        initial_action=city_button.inner_text()
        assert initial_action.startswith('Browse all Homes in ') or initial_action=='Browse by City',path
        assert actions.locator('nav a').nth(1).get_attribute('href')=='/about/',path
        assert actions.evaluate("el=>{const peers=document.querySelector('#other-communities');if(peers)return el.previousElementSibling===peers;const main=document.querySelector('main.inventory-first');if(main)return el.previousElementSibling===main;const results=document.querySelector('main #community-results, .community-directory');return !!results&&!!(results.compareDocumentPosition(el)&Node.DOCUMENT_POSITION_FOLLOWING)}"),path
        assert context.evaluate("el=>el.previousElementSibling?.classList.contains('hero')"),(path,'overview not immediately below hero')
    peers=page.locator('#other-communities')
    if peers.count():
        assert peers.count()==1,path
        assert peers.evaluate("el=>el.previousElementSibling?.matches('main.inventory-first') && !!el.previousElementSibling.querySelector('#available-homes .home-grid')"),(path,'same-city communities must immediately follow inventory')
        assert peers.evaluate("el=>el.nextElementSibling?.matches('#community-guide-actions') && el.nextElementSibling.nextElementSibling?.matches('section.advisor, section.jm-advisor')"),(path,'same-city communities must precede advisor')
        assert peers.evaluate("el=>[...document.querySelectorAll('nav[aria-label=\"New homes by city\"]')].every(n=>!!(el.compareDocumentPosition(n)&Node.DOCUMENT_POSITION_FOLLOWING))"),(path,'same-city communities must precede city links')
    plans=context.locator('[data-seo-plan-examples]')
    initial_plans=plans.all_inner_texts()
    assert not initial_plans,path
    if initial_context is not None:
        assert 'Review floor plans, construction status and estimated ownership costs' not in initial_context,path
        assert 'Floor plan examples:' not in initial_context,path
    nextgen=context.locator('[data-nextgen-context]')
    assert nextgen.count()==0,path
    for i in (1,2,3):
        selector.select_option(LANGS[i])
        expect(page.locator('html')).to_have_attribute('lang',LANGS[i])
        assert page.evaluate("localStorage.getItem('jm-language')")==LANGS[i],path
        snapshot=page.evaluate(SNAPSHOT)
        if initial_context is not None:
            expect(context.locator('h2')).to_have_count(0)
            assert context.locator('p.sub').count()==1,path
            if not retired:
                expect(context.locator('.community-contact-invitation')).to_have_text(next(row[i] for row in ROWS if row[0]=="Please don’t hesitate to contact Justin with any questions or for more information."))
            if initial_action.startswith('Browse all Homes in '):
                city=initial_action.removeprefix('Browse all Homes in ')
                expected=['','Explore todos os imóveis em '+city,'Explore todas las viviendas en '+city,'浏览 '+city+' 的全部房源'][i]
                expect(city_button).to_have_text(expected)
            else:
                expect(city_button).not_to_have_text(initial_action)
            for action in actions.locator('nav a').all():
                assert action.bounding_box()['height']>=44,(path,'overview touch target')
                assert action.evaluate("el=>getComputedStyle(el).borderTopStyle")=='solid',(path,'overview button border')
            assert context.inner_text()!=initial_context,(path,LANGS[i],'buyer context not translated')
            if retired:
                translated_heading=['Explore Nearby Communities','Explore comunidades próximas','Explorar comunidades cercanas','探索附近社区'][i]
                expect(page.get_by_role('heading',name=translated_heading,exact=True)).to_have_count(1)
                expect(page.get_by_role('heading',name='Explore Nearby Communities',exact=True)).to_have_count(0)
            for phrase in ('Explore new construction homes at ','Looking for alternatives to ','Browse new homes in '):
                assert phrase not in context.inner_text(),(path,LANGS[i],phrase,'English residual')
            assert plans.all_inner_texts()==initial_plans,(path,LANGS[i],'floor plan names changed')
            assert nextgen.count()==0,path
        assert snapshot['cards']==baseline['cards'], (path,LANGS[i],'listing IDs or public prices changed')
        for row in ROWS:
            if row[0] in baseline['labels'] and row[i]!=row[0]:
                assert row[i] in snapshot['labels'], (path,LANGS[i],row[0],'missing translated label')
                assert row[0] not in snapshot['labels'], (path,LANGS[i],row[0],'English residual')
    page.reload(wait_until='domcontentloaded')
    expect(page.locator('#jm-language')).to_have_value('zh-CN')
    expect(page.locator('html')).to_have_attribute('lang','zh-CN')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',default='.')
    parser.add_argument('--mode',choices=['fixture','refresh','production'],default='fixture')
    args=parser.parse_args()
    root=Path(args.root).resolve()
    paths=routes(root,args.mode)
    if args.mode!='fixture':
        assert paths, 'No generated pages selected'
    server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(QuietHandler,directory=str(root)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    origin='http://127.0.0.1:'+str(server.server_port)
    try:
        with sync_playwright() as p:
            for engine,viewport in [(p.chromium,{'width':1440,'height':900}),(p.webkit,{'width':390,'height':844})]:
                browser=engine.launch()
                context=browser.new_context(viewport=viewport)
                # Local site only; never contact external services or send a message.
                context.route('**/*',lambda route: route.continue_() if route.request.url.startswith(origin+'/') else route.abort())
                page=context.new_page()
                fixture(page,origin)
                for path in paths:
                    inspect_page(page,origin,path)
                print('PASS',engine.name,args.mode,len(paths),'routes, four languages, dynamic fixtures, SMS intent, stable inventory IDs/prices')
                browser.close()
    finally:
        server.shutdown()
        server.server_close()

if __name__=='__main__':
    main()
