import os, json, urllib.request, datetime, ssl

# --- CONFIG ---
FILENAME = "MLB_PRO_ADVISORY.html"
PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), FILENAME)

ctx = ssl.create_default_context()
ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE

# Bullpen ERA Rankings (Lower is Better)
BULLPEN_STATS = {
    "Cleveland Guardians": 2.80, "Milwaukee Brewers": 3.10, "New York Yankees": 3.25, 
    "Atlanta Braves": 3.40, "Los Angeles Dodgers": 3.50, "Houston Astros": 4.80,
    "Colorado Rockies": 5.10, "Chicago White Sox": 5.40, "Miami Marlins": 4.95
}

# MLB Park Factors for Runs (1 = Most Batter Friendly, 30 = Most Pitcher Friendly)
PARK_RANKS = {
    "Coors": 1, "Great American": 2, "Fenway": 3, "Guaranteed Rate": 4, 
    "Kauffman": 5, "Citizens Bank": 6, "Dodger": 7, "Chase": 8, 
    "Globe Life": 9, "Truist": 10, "Camden": 11, "Wrigley": 12, 
    "Progressive": 13, "Nationals": 14, "Angel": 15, "Rogers": 16, 
    "Minute Maid": 17, "Target": 18, "Yankee": 19, "Comerica": 20, 
    "PNC": 21, "loanDepot": 22, "Marlins": 22, "Tropicana": 23, 
    "Oracle": 24, "Citi": 25, "Busch": 26, "Coliseum": 27, 
    "Petco": 28, "T-Mobile": 30
}
def get_park_rank(venue_name):
    if not venue_name: return "N/A"
    for park, rank in PARK_RANKS.items():
        if park.lower() in venue_name.lower():
            return rank
    return "N/A"

def get_real_stats(pitcher_id):
    # BASELINE: Used if pitcher is TBD or a Rookie with no stats
    baseline = {"era": 4.50, "k9": 7.5, "bb9": 3.0, "whip": 1.30, "hand": "R"}
    if not pitcher_id: 
        return baseline
    try:
        url = f"https://statsapi.mlb.com/api/v1/people/{pitcher_id}/stats?stats=season&group=pitching"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = json.loads(urllib.request.urlopen(req, timeout=5, context=ctx).read())
        
        p_url = f"https://statsapi.mlb.com/api/v1/people/{pitcher_id}"
        p_resp = json.loads(urllib.request.urlopen(urllib.request.Request(p_url), timeout=5, context=ctx).read())
        
        # Safely grab handedness
        hand = p_resp.get('people', [{}])[0].get('pitchHand', {}).get('code', 'R')
        
        # If no stats available (e.g. debut), fallback to baseline with correct hand
        if 'stats' not in resp or not resp['stats'] or 'splits' not in resp['stats'][0] or not resp['stats'][0]['splits']:
            baseline['hand'] = hand
            return baseline
            
        splits = resp['stats'][0]['splits'][0].get('stat', {})
        return {
            "era": float(splits.get('era', 4.50)),
            "k9": float(splits.get('strikeoutsPer9Inn', 7.5)),
            "bb9": float(splits.get('walksPer9Inn', 3.0)),
            "whip": float(splits.get('whip', 1.30)),
            "hand": hand
        }
    except Exception as e: 
        return baseline

def get_live_mlb_data():
    print("⚾ Syncing Pro MLB Data (Pitchers + Handedness + Bullpens + Park Factors)...")
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    url = f"https://statsapi.mlb.com/api/v1/schedule?sportId=1&date={today}&hydrate=probablePitcher"
    
    try:
        data = json.loads(urllib.request.urlopen(urllib.request.Request(url), context=ctx).read())
        games = []
        if 'dates' in data and len(data['dates']) > 0:
            for g in data['dates'][0]['games']:
                away_t = g['teams']['away']['team']['name']
                home_t = g['teams']['home']['team']['name']
                
                a_obj = g['teams']['away'].get('probablePitcher', {})
                h_obj = g['teams']['home'].get('probablePitcher', {})
                
                a_pitch = a_obj.get('fullName', 'TBD')
                h_pitch = h_obj.get('fullName', 'TBD')
                
                a_prof = get_real_stats(a_obj.get('id'))
                h_prof = get_real_stats(h_obj.get('id'))
                
                venue_name = g.get('venue', {}).get('name', 'Stadium')
                park_rank = get_park_rank(venue_name)
                
                games.append({
                    "game": f"{away_t} @ {home_t}",
                    "venue": venue_name,
                    "park_rank": park_rank,
                    "a_team": away_t, "h_team": home_t,
                    "a_pitch": a_pitch, "h_pitch": h_pitch,
                    "a_prof": a_prof, "h_prof": h_prof,
                    "a_pen": BULLPEN_STATS.get(away_t, 4.10), 
                    "h_pen": BULLPEN_STATS.get(home_t, 4.10)
                })
        return games
    except Exception as e: 
        print(f"⚠️ API Error: {e}")
        return []

LIVE_MLB_DATA = get_live_mlb_data()
RAW_HTML_PART_1 = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>MLB Pro Advisory | Syndicate Suite</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg: #000000; --card-bg: #0d0d0d; --text-main: #ffffff; --text-muted: #888888;
            --accent: #ffffff; --win: #00ff41; --loss: #ff073a; --border: #1f1f1f;
        }
        body { background-color: var(--bg); color: var(--text-main); font-family: 'Inter', sans-serif; padding: 20px; margin: 0; display: flex; justify-content: center; }
        .container { max-width: 500px; width: 100%; }
        .header { text-align: center; border-bottom: 2px solid var(--border); padding-bottom: 15px; margin-bottom: 20px; }
        .brand { font-size: 26px; font-weight: 800; color: var(--accent); letter-spacing: 1px; margin-bottom: 5px; }
        .report-title { font-size: 13px; color: var(--text-muted); text-transform: uppercase; letter-spacing: 2px; }
        .panel { background: var(--card-bg); border: 1px solid var(--border); border-radius: 10px; padding: 20px; margin-bottom: 20px; box-shadow: 0 4px 10px rgba(0,0,0,0.8); }
        .label { font-size: 11px; color: var(--text-muted); text-transform: uppercase; margin-bottom: 8px; font-weight: 800; display: block; }
        select { width: 100%; padding: 12px; background: #111; color: #fff; border: 1px solid var(--border); border-radius: 6px; font-family: 'Inter'; font-size: 14px; margin-bottom: 15px; outline: none; }
        .env-box { background: rgba(255, 255, 255, 0.05); padding: 15px; border-radius: 6px; border-left: 4px solid var(--accent); font-size: 13px; line-height: 1.6; border: 1px solid var(--border); }
        .btn { width: 100%; background: rgba(0, 255, 65, 0.1); color: var(--win); border: 1px solid rgba(0,255,65,0.4); padding: 15px; border-radius: 8px; font-weight: 800; font-size: 14px; margin-top: 15px; cursor: pointer; text-transform: uppercase; letter-spacing: 1px; transition: 0.2s; }
        .btn:hover { background: rgba(0, 255, 65, 0.2); }
        .chain-box { background: var(--bg); padding: 15px; border-radius: 8px; border-left: 4px solid var(--win); border: 1px solid var(--border); margin-top: 15px; }
        .leg-text { font-size: 14px; margin-bottom: 12px; line-height: 1.4; border-bottom: 1px solid var(--border); padding-bottom: 10px;}
        .leg-text:last-child { border-bottom: none; margin-bottom: 0; padding-bottom: 0; }
        .results-grid { display: flex; gap: 15px; margin-top: 15px; text-align: center; }
        .metric-card { flex: 1; background: var(--bg); padding: 15px; border-radius: 8px; border: 1px solid var(--border); }
        .conf-val { font-size: 28px; font-weight: 800; margin-top: 5px; }
        
        .no-games { text-align: center; color: var(--loss); font-weight: 800; padding: 20px; border: 1px solid var(--loss); border-radius: 8px; background: rgba(255, 7, 58, 0.1); }
    </style>
</head>
<body>
<div class="container">
    <div class="header">
        <div class="brand">@AGameAaron</div>
        <div class="report-title">Syndicate Suite • Pro Advisory</div>
    </div>
    
    <div id="mainContent">
        <div class="panel">
            <span class="label">Target Matchup</span>
            <select id="gameSelect" onchange="updateEnv()"></select>
            <div class="env-box" id="envData"></div>
            <button class="btn" onclick="runEngine()">Run Correlation Engine</button>
        </div>

        <div class="panel" id="results" style="display:none; border-color: var(--win);">
            <span class="label" style="color: var(--win);">Algorithmic Chain</span>
            <div class="chain-box" id="chainOut"></div>
            <div class="results-grid">
                <div class="metric-card">
                    <span class="label">System Confidence</span>
                    <div id="confOut" class="conf-val"></div>
                </div>
            </div>
        </div>
    </div>
</div>
"""
RAW_HTML_PART_2 = """
<script>
    const DATA = INJECT_LIVE_DATA;
    
    if (!DATA || DATA.length === 0) {
        document.getElementById('mainContent').innerHTML = '<div class="no-games">⚠️ NO ACTIVE GAMES FOUND FOR TODAY OR DATA FAILED TO LOAD. CHECK BACK LATER.</div>';
    } else {
        const gSelect = document.getElementById('gameSelect');
        
        // FIX: Explicitly set the option values so mobile browsers map the index perfectly
        function updateGames() { 
            gSelect.innerHTML = ''; 
            DATA.forEach((g, i) => {
                let opt = document.createElement('option');
                opt.value = i;
                opt.text = g.game;
                gSelect.appendChild(opt);
            });
            updateEnv(); 
        }
        
        function updateEnv() {
            const g = DATA[gSelect.value];
            if(!g) return;
            
            let h_dot = '⚫'; let a_dot = '⚫';
            if (g.h_prof.era < g.a_prof.era) { h_dot = '🟢'; } 
            else if (g.a_prof.era < g.h_prof.era) { a_dot = '🟢'; } 
            else { h_dot = '🟢'; a_dot = '🟢'; }

            let parkDisplay = `<span style="color: var(--text-muted); font-size:11px; margin-left:5px;">(Rank: #${g.park_rank})</span>`;
            if (g.park_rank !== "N/A" && g.park_rank <= 10) {
                parkDisplay = `<span style="background: rgba(0, 255, 65, 0.1); color: var(--win); padding: 3px 8px; border-radius: 4px; font-size: 11px; font-weight: 800; margin-left: 5px; border: 1px solid rgba(0, 255, 65, 0.3);">HITTER PARK #${g.park_rank}</span>`;
            } else if (g.park_rank !== "N/A" && g.park_rank >= 25) {
                parkDisplay = `<span style="background: rgba(255, 7, 58, 0.1); color: var(--loss); padding: 3px 8px; border-radius: 4px; font-size: 11px; font-weight: 800; margin-left: 5px; border: 1px solid rgba(255, 7, 58, 0.3);">PITCHER PARK #${g.park_rank}</span>`;
            }

            document.getElementById('envData').innerHTML = `🏟️ <b>Venue:</b> ${g.venue} ${parkDisplay}<br><br>
            ${h_dot} <b>Home (${g.h_team}): ${g.h_pitch}</b><br>
            <span style="color:var(--text-muted)">${g.h_prof.era} ERA | ${g.h_prof.k9} K/9 | ${g.h_prof.whip} WHIP | (${g.h_prof.hand}HP)</span><br><br>
            ${a_dot} <b>Away (${g.a_team}): ${g.a_pitch}</b><br>
            <span style="color:var(--text-muted)">${g.a_prof.era} ERA | ${g.a_prof.k9} K/9 | ${g.a_prof.whip} WHIP | (${g.a_prof.hand}HP)</span>`;
            document.getElementById('results').style.display = 'none';
        }
        
        function runEngine() {
            const g = DATA[gSelect.value];
            let conf = 73.0 + (Math.random() * 4);
            let leg1, leg2;
            
            const targetAway = g.a_prof.era >= g.h_prof.era;
            const p = targetAway ? g.a_prof : g.h_prof;
            const pName = targetAway ? g.a_pitch : g.h_pitch;
            const batTeam = targetAway ? g.h_team : g.a_team;
            const pen = targetAway ? g.a_pen : g.h_pen;
            const specialty = p.hand === 'L' ? "Lefty-Masher" : "RHP Specialist";

            if(pen > 4.4) conf += 7;
            if(p.whip > 1.38) conf += 4;
            
            let parkNote = "";
            if (g.park_rank !== "N/A") {
                if (g.park_rank <= 10) { conf += 5; parkNote = ` + Elite Hitting Environment`; } 
                else if (g.park_rank >= 25) { conf -= 4; }
            }

            if (p.bb9 >= 3.6) {
                leg1 = `⚾ <b>${pName}:</b> Over 1.5 Walks Allowed<br><small style="color:var(--text-muted);">(Struggling with a high ${p.bb9} BB/9 Command)</small>`;
                conf += 2;
            } else if (p.whip >= 1.35) {
                leg1 = `⚾ <b>${pName}:</b> Over 5.5 Hits Allowed<br><small style="color:var(--text-muted);">(Massive baseline base traffic via ${p.whip} WHIP)</small>`;
                conf += 3;
            } else if (p.k9 < 7.2) {
                leg1 = `⚾ <b>${pName}:</b> Under 4.5 Strikeouts<br><small style="color:var(--text-muted);">(Low contact missing ability with a ${p.k9} K/9)</small>`;
            } else {
                leg1 = `⚾ <b>${pName}:</b> Under 17.5 Outs Recorded<br><small style="color:var(--text-muted);">(High ${p.era} ERA creates early exit risk)</small>`;
            }

            leg2 = `⚾ <b>${batTeam} ${specialty}:</b> Over 0.5 Runs Scored<br><small style="color:var(--text-muted);">(Target Batter vs ${p.hand}HP Starter + Weak Bullpen${parkNote})</small>`;
            
            if (conf > 92.5) conf = 92.5;

            document.getElementById('confOut').innerHTML = conf.toFixed(1) + "%";
            document.getElementById('confOut').style.color = conf > 82 ? "var(--win)" : "#ffffff";
            document.getElementById('chainOut').innerHTML = `<div class="leg-text">🔗 ${leg1}</div><div class="leg-text">🔗 ${leg2}</div>`;
            document.getElementById('results').style.display = 'block';
        }
        updateGames();
    }
</script>
</body>
</html>
"""

# --- EXECUTION ---
try:
    final_html = (RAW_HTML_PART_1 + RAW_HTML_PART_2).replace("INJECT_LIVE_DATA", json.dumps(LIVE_MLB_DATA))
    with open(PATH, "w", encoding="utf-8") as f:
        f.write(final_html)
    print(f"✅ PRO-HYBRID SCRAPER GENERATED SUCCESSFULLY ({len(LIVE_MLB_DATA)} games found)")
    print(f"📍 FILE SAVED AS: {FILENAME}")
except Exception as e:
    print(f"❌ CRITICAL ERROR: {e}")
