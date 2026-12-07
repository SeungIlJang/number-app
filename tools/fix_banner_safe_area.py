# -*- coding: utf-8 -*-
"""하단 배너에 가려지는 바닥 UI를 비켜세운다 (1회성 패치, v4.3)

AdMob 배너는 웹뷰를 '줄이는' 게 아니라 웹뷰 '위에' 떠서 바닥을 덮는다.
그런데 이 파일 어디에도 배너 높이만큼 비워둔 자리가 없었다. 360 폭에서 각 화면을
끝까지 스크롤한 채, 바닥에서 제일 아래 '누르는 것'까지 거리를 재 보니:

    홈            일일 미션 박스    95px   안전
    오늘의 도전   도전!            284px   안전
    결과창        한 판 더/홈/공유   51px   ← 50dp 배너와 1px 차이
    랭크 7단계    닫기              25px   ← 아래 절반이 배너 뒤
    도움말(전문)  알겠어요       86/16px   ← 작은 화면(640)에서 겹침
    상점          닫기          58/-11px   ← 작은 화면에선 화면 밖 + 배너 뒤

게다가 showBanner 가 margin:safeBottomInset() 을 넘긴다 → 제스처 바가 있는 기기에선
배너가 그만큼 위로 올라오고, 가리는 띠가 24~74px / 48~98px 로 올라붙는다.
그러면 위의 51·25·58·86px 이 전부 띠 안에 들어가고, 특히 결과창의
'한 판 더 / 홈 / 공유'가 거의 통째로 배너 뒤로 간다. 그 자리를 누르면
사용자가 우리 광고를 누르게 된다(무효 트래픽 + 당장 게임이 안 넘어간다).

고치는 법 — 자리 비우기는 CSS 변수 하나로만 한다.

  1) --adPad = (배너를 띄운 margin) + (실제 배너 높이).
     패널들의 bottom 을 그만큼 올린다. 배너가 없으면 0px 이라 레이아웃 불변.
     ⚠️ 패널마다 padding-bottom 을 따로 더하면 또 어긋난다. 한 군데서만 한다.

  2) 높이는 bannerAdSizeChanged 로 실제값을 받되, 이벤트가 안 와도
     showBanner 가 먼저 표준 50dp 로 비워둔다(가려지는 쪽이 더 나쁘다).
     재고가 없어 못 띄우면(bannerAdFailedToLoad) 비워둔 자리를 돌려준다.
     같은 문제를 모두의 딱지치기가 먼저 고쳤다(games b3044dc) — 그쪽은
     ADAPTIVE_BANNER 라 높이가 32/50/90dp 로 달라져서 추정식이 필요했지만,
     이 게임은 adSize:'BANNER' 고정이라 50dp 하나면 된다. 광고 가장자리에
     UI 가 닿지 않게 두는 여유 6px(BANNER_GUARD)는 그쪽과 같게 맞췄다.
     ⚠️ 나중에 adSize 를 ADAPTIVE_BANNER 로 바꾸면 AD_BANNER_H 도 같이 고쳐야 한다.

  3) 바닥을 끌어올리면 '스크롤이 없는 패널'은 오히려 더 잘린다. 두 곳을 같이 고친다.
     - 상점: overflow 가 없어 작은 화면에선 배너 없이도 '닫기'가 화면 밖이었다 → 스크롤.
     - 랭킹·도움말: justify-content:center + overflow 없음 → 내용이 길면 제목과 버튼이
       같이 잘리고 스크롤로 닿을 수도 없다. 양 끝 auto 마진으로 센터링을 바꾸면
       짧을 때는 가운데, 길 때는 위에서부터 쌓이고 스크롤로 닿는다.
"""
import io, os, sys

P = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'games', 'number.html'))
s = io.open(P, encoding='utf-8').read()


def sub(a, b):
    global s
    n = s.count(a)
    if n != 1:
        # 콘솔이 cp949 라 한글/이모지를 그대로 찍으면 죽는다 — ascii 로 이스케이프해서 보여준다
        print('matched %d, expected 1: %s' % (n, ascii(a[:90])))
        sys.exit(1)
    s = s.replace(a, b)


# ─────────────────────────────────────────────────────────────────
# 1. CSS — 배너가 덮는 띠만큼 패널 바닥을 올린다
# ─────────────────────────────────────────────────────────────────
sub("""</style></head>""",
    """  /* ── \U0001F4E3 하단 배너 자리 비우기 ──────────────────────────────
     AdMob 배너는 웹뷰를 줄이는 게 아니라 웹뷰 '위에' 떠서 바닥을 덮는다.
     그래서 배너가 떠 있는 동안만 패널 바닥을 그만큼 끌어올린다.
       --adPad = showBanner 에 넘긴 margin + 실제 배너 높이 + 여유 6px
     배너가 없으면 0px 이라 레이아웃은 한 픽셀도 안 바뀐다.
     ⚠️ 패널마다 padding 을 따로 손대면 또 어긋난다 — 자리 비우기는 이 블록에서만. */
  :root{--adPad:0px}
  #start,#over,#lb,#shop,#ranks,#daily,#help{bottom:var(--adPad)}
  #ver{bottom:calc(6px + env(safe-area-inset-bottom,0px) + var(--adPad))}
  /* 상점은 스크롤이 없어서 360x640 에서는 배너 없이도 '닫기'가 화면 밖으로 11px
     잘려 있었다. 바닥을 더 끌어올리면 더 안 보이니 다른 패널처럼 스크롤을 준다. */
  #shop{overflow-y:auto;-webkit-overflow-scrolling:touch}
  /* 랭킹·도움말은 justify-content:center 에 overflow 가 없어서, 내용이 화면보다
     길면 제목과 '닫기'가 같이 잘리고 스크롤로 닿을 수도 없다.
     양 끝 auto 마진으로 센터링을 바꾸면 짧을 때는 가운데, 길 때는 위에서부터
     쌓이고 스크롤로 닿는다. */
  #lb,#help{justify-content:flex-start;overflow-y:auto;-webkit-overflow-scrolling:touch}
  #lb>h1,#help>h1{margin-top:auto}
  #lbClose,#helpClose{margin-bottom:auto}
</style></head>""")


# ─────────────────────────────────────────────────────────────────
# 2. JS — --adPad 를 관리한다 (initAdMob 보다 먼저 선언해야 TDZ 가 안 난다)
# ─────────────────────────────────────────────────────────────────
sub("""let admobReady=false, adPlaying=false;""",
    """// \U0001F4E3 배너가 덮는 바닥 띠를 CSS 에 알려주고(--adPad) 패널들을 비켜세운다.
// 이걸 안 하면 결과창 '한 판 더'·랭크 '닫기' 가 배너 뒤로 들어가고,
// 그 자리를 누르면 사용자가 우리 광고를 누르게 된다(무효 트래픽).
// ⚠️ 아래 initAdMob 의 리스너가 reserveForBanner/setAdPad 를 쓰므로 그보다 먼저 선언한다.
// 이 게임은 adSize:'BANNER' 고정(320x50)이라 높이가 하나다. ADAPTIVE_BANNER 로
// 바꾸면 화면 높이에 따라 32/50/90dp 로 달라지니 이 값도 같이 고쳐야 한다.
const AD_BANNER_H=50;      // bannerAdSizeChanged 가 오면 실제값으로 교체된다
const AD_BANNER_GUARD=6;   // 광고 가장자리에 버튼이 닿지 않게 두는 여유
let adPad=0, bannerMargin=0;
function setAdPad(px){ px=Math.max(0,Math.round(px||0)); if(px===adPad) return; adPad=px;
  try{ document.documentElement.style.setProperty('--adPad', px+'px'); }catch(e){} }
function reserveForBanner(h){ setAdPad(bannerMargin + (h||0) + AD_BANNER_GUARD); }
let admobReady=false, adPlaying=false;""")

sub("""await C.Plugins.AdMob.initialize({initializeForTesting:AD_USE_TEST}); admobReady=true; if(state==='start') showBanner(); }""",
    """await C.Plugins.AdMob.initialize({initializeForTesting:AD_USE_TEST}); admobReady=true;
    const _A=C.Plugins.AdMob;
    // 실제 배너 높이(dp)가 오면 비워둔 자리를 그 값으로 맞춘다. 이벤트가 안 와도
    // showBanner 가 AD_BANNER_H 로 미리 비워놨기 때문에 가려지는 일은 없다.
    try{ _A.addListener('bannerAdSizeChanged', sz=>{ const h=sz&&(sz.height!=null?sz.height:(sz.size&&sz.size.height)); if(h>0 && bannerShown) reserveForBanner(h); }); }catch(_e){}
    // 재고가 없어 못 띄우면 비워둔 자리를 돌려준다 — 바닥의 빈 띠가 버그처럼 보인다.
    try{ _A.addListener('bannerAdFailedToLoad', ()=>setAdPad(0)); }catch(_e){}
    if(state==='start') showBanner(); }""")

sub("""  const _A=C.Plugins.AdMob; const _opt={ adId: bannerId, adSize:'BANNER', position:'BOTTOM_CENTER', margin:safeBottomInset(), isTesting:AD_USE_TEST }; try{""",
    """  const _A=C.Plugins.AdMob; bannerMargin=safeBottomInset();
  const _opt={ adId: bannerId, adSize:'BANNER', position:'BOTTOM_CENTER', margin:bannerMargin, isTesting:AD_USE_TEST };
  reserveForBanner(AD_BANNER_H);   // 실제 높이를 기다리지 않고 먼저 비운다(리스너가 안 와도 안 가려지게)
  try{""")

sub("""bannerCreated=true; } }catch(e){ bannerShown=false; }""",
    """bannerCreated=true; } }catch(e){ bannerShown=false; setAdPad(0); }""")

sub("""|| !bannerShown) return; bannerShown=false; try{ await C.Plugins.AdMob.hideBanner(); }catch(e){} }""",
    """|| !bannerShown) return; bannerShown=false; setAdPad(0); try{ await C.Plugins.AdMob.hideBanner(); }catch(e){} }""")


# ─────────────────────────────────────────────────────────────────
# 3. 버전 문자열
# ─────────────────────────────────────────────────────────────────
sub("""<b id="clVer">v4.2</b> · <span id="clNote">콤보 배수는 <b>길게 갈수록</b> 올라가요 · \U0001F31F골든은 <b>배수 +2</b>로</span>""",
    """<b id="clVer">v4.3</b> · <span id="clNote">하단 광고가 <b>버튼을 가리지 않도록</b> 수정 · 상점·랭킹 화면 스크롤</span>""")
sub("""<div id="ver">v4.2 · 콤보 배수·골든 재조정</div>""",
    """<div id="ver">v4.3 · 배너 가림 수정</div>""")


if 'const ADS_ENABLED=true' not in s:
    print('ADS_ENABLED=true 가 사라졌다 — 중단')
    sys.exit(1)
if s.count('--adPad') < 5:
    print('--adPad 치환이 덜 됐다 — 중단')
    sys.exit(1)

io.open(P, 'w', encoding='utf-8').write(s)
print('fix_banner_safe_area: ok')
