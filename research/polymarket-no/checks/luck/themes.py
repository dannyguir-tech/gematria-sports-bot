"""GROUPING RULE, written before any result per question was looked at (only the question texts were read).
A question belongs to the FIRST theme whose pattern matches its text (order matters: the war or country named is stronger than the politician named).
fine  = same person / country / war / company; a question that matches nothing is its own group (event id).
broad = four or five big blocks that can move together on one news day.
Groups used for resampling: (a) fine theme over the whole period, (b) month of the scheduled end, (c) fine theme x month of the scheduled end, (d) broad block x quarter."""
import re
FINE=[
 ('iran',r"\biran|hormuz|khamenei|pahlavi|kharg|tunb|farsi island|abu musa|hengam|isfahan|fordow|pezeshkian|araghchi|enriched uranium"),
 ('yemen',r"houthi|yemen|sanaa|\baden\b|bab el-mandeb|perim|suez|saudi"),
 ('russia-ukraine-nato',r"russia|ukrain|putin|zelensk|donetsk|donbas|crimea|kursk|kupiansk|pokrovsk|lyman|orikhiv|dobropillia|huliaipole|kostyantynivka|sloviansk|nord stream|kadyrov|\bnato\b|yermak|fedorov|belarus|tomahawk|kremlin|moscow"),
 ('israel-gaza-syria-lebanon',r"israel|netanyahu|\bgaza|hamas|hezbollah|\bidf\b|lebanon|beirut|syria|sharaa|assad|damascus|abraham accords|abbas|palest|sinwar|qassem|deri out|philadelphi|tel aviv|iraq|\bkrg\b"),
 ('china-taiwan',r"\bchina|chinese|taiwan|xi jinping|\bxi\b|lai ching|cho jung|politburo|zhang youxia|ren zhengfei|jimmy lai|hong kong|deepseek"),
 ('latin-america',r"venezuela|maduro|machado|\bcuba|castro|d[ií]az-canel|mexico|sheinbaum|colombia|petro\b|panama|guyana|delcy|cilia flores|cartel|bolivia|brazil|bolsonaro|moraes|lula|milei|argentin|chile|el salvador|peru|ecuador"),
 ('korea',r"korea|yoon|lee jae|kim jong|han duck|\bppp\b|lee jun-seok|choo kyung|park sung|jang dong"),
 ('nuclear-weapon-any',r"nuclear weapon|nuke"),
 ('epstein',r"epstein|maxwell|prince andrew"),
 ('fed',r"powell|\bfed\b|lisa cook|warsh|\bfomc\b|fed governor"),
 ('ai-openai',r"openai|altman|\bgpt|chatgpt|anthropic|claude|amodei|gemini|\bai\b|\bagi\b|frontiermath|humanity.s last|\bllm|karpathy|cluely|grok"),
 ('nvidia-huang',r"nvidia|huang|vera rubin|gpu compute"),
 ('musk-tesla-spacex',r"musk|\belon|tesla|spacex|starship|optimus|\bdoge\b|doge-1|grimes|nikita bier"),
 ('data-center-moratorium',r"data center"),
 ('disease',r"plague|pandemic|covid|coronavirus|bird flu|monkeypox|mpox|\bcdc\b|\bwho\b|vaccine|h5n1"),
 ('trump-and-his-people',r"trump|vance|hegseth|bondi|kash patel|rubio|lutnick|greenland|insurrection act|25th|white house|\brfk|save act|h\.r\. 22|noem|gabbard|guilfoyle|zacharia|national guard|tariff"),
 ('biden-harris-democrats',r"biden|harris|obama|clinton|newsom|walz|omar|pelosi|fetterman|mamdani|cuomo|eric adams|\baoc\b|schumer|swalwell|minnesota|minneapolis|democratic"),
 ('us-government-and-courts',r"supreme court|scotus|alito|sotomayor|congress|senate|house |shutdown|filibuster|speaker|u\.s\.|\bus\b|\bfbi\b|\bice\b|weed resched|clarity act|crypto market structure|deport|irs\b|comey|jan(uary)? 6"),
 ('france',r"macron|lecornu|french|france|bardella|bayrou|sarkozy|le pen|barnier"),
 ('uk',r"starmer|burnham|farage|\buk\b|u\.k\.|sunak|falkland|polanski|badenoch|reeves|harry & meghan"),
 ('germany',r"merz|german|scholz|\bafd\b"),
 ('spain',r"s[aá]nchez|spain|zapatero"),
 ('india-pakistan',r"\bindia|pakistan|modi\b|kashmir"),
 ('japan',r"japan|takaichi|ishiba"),
 ('italy',r"meloni|italy"),
 ('turkey',r"erdo|turkey|imamo"),
 ('canada',r"canad|trudeau|alberta|poilievre|carney"),
 ('netherlands',r"dutch|netherlands|schoof|vvd"),
 ('celebrity-diddy-tate-clavicular',r"diddy|jay-z|\btate\b|clavicular"),
 ('swift',r"taylor swift|kelce"),
 ('kanye',r"kanye|\bye\b"),
 ('gta',r"gta"),
 ('apple',r"apple|tim cook"),
 ('mrbeast',r"mrbeast"),
 ('tiktok-meta',r"tiktok|zuckerberg|meta be|facebook"),
 ('crypto',r"bitcoin|satoshi|\bsbf\b|consensys|ethereum|solana|\bxrp\b"),
 ('math-prize',r"millennium prize|riemann|navier|rsa-2048"),
]
FINE=[(k,re.compile(p,re.I)) for k,p in FINE]
BROAD={'iran':'middle-east','yemen':'middle-east','israel-gaza-syria-lebanon':'middle-east','russia-ukraine-nato':'russia-ukraine','china-taiwan':'asia','korea':'asia','japan':'asia','india-pakistan':'asia','nuclear-weapon-any':'russia-ukraine',
 'epstein':'us-politics','fed':'us-politics','trump-and-his-people':'us-politics','biden-harris-democrats':'us-politics','us-government-and-courts':'us-politics','latin-america':'latin-america',
 'france':'europe','uk':'europe','germany':'europe','spain':'europe','italy':'europe','turkey':'europe','netherlands':'europe','canada':'us-politics',
 'ai-openai':'tech','nvidia-huang':'tech','musk-tesla-spacex':'tech','data-center-moratorium':'tech','apple':'tech','crypto':'tech','math-prize':'tech','tiktok-meta':'tech'}
def fine(q,ev):
    q=(q or '').replace('’',"'")
    for k,p in FINE:
        if p.search(q): return k
    return f'single:{ev}'
def broad(f): return BROAD.get(f,'rest')
