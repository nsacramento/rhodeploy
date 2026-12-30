# Rho — Deploy Checklist

## One-time Supabase setup (new tables)
Run `supabase_setup.sql` in the Supabase Dashboard → SQL editor.
Creates: `profiles`, `instructor_students`, `instructor_invites`, `instructor_skill_ratings`
and adds instructor-read policies to `flights` and `skill_log`.

## Migration 001 (aircraft, tail number, brief timestamps)
Run `supabase_migration_001.sql` in the Supabase Dashboard → SQL editor **after** the setup script.
- Adds `aircraft_type`, `tail_number` columns to `profiles` and `flights`
- Adds `brief_at` (TIMESTAMPTZ) to `flights`
- Adds RLS policy so students can read their own instructor ratings

## Migration 003 (security + My Files + favorites)
Run `supabase_migration_003_security_my_files.sql` **before** deploying the code that uses it.
- Instructor links can only be created from a valid, unused, unexpired invite
- Private `user_documents` table and `user-files` storage bucket for My Files
- `favorites` column on `profiles`
- Its last query lists existing instructor links. Check you recognize every pair.
(Migration 002 was for Middle Seat, which moved out of Rho. Its tables are unused and can stay.)

## Install Python dependencies
```bash
pip3 install contextily --break-system-packages
```
(matplotlib and shapely should already be present from earlier sessions)

## Environment variables
| Variable | Purpose | Default |
|---|---|---|
| `RHO_BASE_URL` | Base URL for invite links | `http://localhost:8501` |
| `SUPABASE_URL` | Supabase project URL | — (required) |
| `SUPABASE_KEY` | Supabase anon key | — (required) |

Set `RHO_BASE_URL` to your public URL in production (e.g. `https://rho.yourdomain.com`).

## Run locally
```bash
cd /Users/nic/Documents/Claude/Projects/Co-Pilot
streamlit run app.py
```

---

## Sprint history

### Tasks 45–50 (latest sprint)
- `app.py` — Home/Dashboard page, aircraft type + tail in briefs, historical brief viewer,
  winds-aloft expander, timestamps, delete confirmation, profile prompt banner,
  instructor ratings + discrepancy view for students, invite URL from env var
- `profile.py` — aircraft_type + tail_number save/load
- `flights.py` — aircraft_type, tail_number, brief_at on create_flight()
- `cheatsheet.py` — V-speeds strip before emergency section
- `kneeboard.py` — V-speeds reference section before pre-departure checklist
- `aircraft.py` — 9 preset aircraft with full POH data (NEW)
- `weather.py` — winds-aloft fetch + decode
- `insights.py` — winds_aloft key in brief dict
- `supabase_migration_001.sql` — columns + student RLS policy (NEW)

### Earlier sprints
- `acs.py` — pilot-friendly skill names (IDs unchanged)
- `profile.py` — NEW: user profile CRUD
- `instructor.py` — NEW: invite + rating logic
- `map_utils.py` — NEW: shared route map (contextily tiles)
- `cheatsheet.py` — replaced private map fn with map_utils
- `kneeboard.py` — replaced private map fn with map_utils
- `app.py` — profile/instructor pages, nav update, map_utils wiring
- `weather.py` — altimeter hPa → inHg fix
- `routing.py` — altitude filtering + route ordering
- `insights.py` — airspace radius + cruise_alt pass-through

## 2026-12-29 update: guest mode, stay signed in, data sources
- New files: `session_cookie.py`, `checklist_view.py`. No database changes. `extra-streamlit-components` is no longer used.
- Data sources changed because their owners changed them: TFRs now come from the FAA map service (`tfr.py`), the route map uses the
  USGS National Map (`map_utils.py`), and winds aloft are typed in by the pilot because the coded tables ended on 2026-11-03.
- Rule: a source that fails must show as "couldn't check" and cap the go/no-go at CAUTION. Never show it as "none".
- Sign-in: the browser holds a refresh token cookie. Supabase replaces it on every use, so only `auth.py` may refresh it.
- `sources.py`: Data Sources page and the public check at `/?status=1`. Add every new source to both SOURCES and CHECKS.
- Frequencies now come only from the FAA (`comms.py`): each 28-day file is fetched automatically, and `rho/modules/faa_freqs.json.gz`
  is the copy used if that fails. This file exists only in `rho/modules/`. To refresh it: `python make_faa_freqs.py FRQ.csv`.
- Games (Train > Games, no login): `cloud_builder.py`, `metar_game.py`, and their `_js.py` screens.
- Every page has its own address (`ADDRESSES` in `app.py`), such as `/games`, `/airport-signs`, `/airspace`, `/crack-the-metar`.
  Links to a game skip the landing page.
- `taxi_map.py` + `signs_game.py`: FAA taxi maps, routes and signs. `airspace_game.py`: slices of FAA airspace, and `RULES`,
  the one place the entry and weather requirements are written. `wx_code.py`: METAR remarks, TAFs, pilot reports, shorthand.
  Saved copies for when the FAA doesn't answer live only in `rho/modules/`: `taxi_ksrq.json`, `airspace_ktpa.json`.
- `source_check.py` runs every morning on GitHub (`.github/workflows/source-check.yml`) and emails you only if a source fails twice.
  GitHub pauses scheduled runs after 60 days without a push. Restart it under Actions.
- `rho/modules/airport_names.json.gz`: airport names from the FAA frequency file. The checkride chart loads the FAA's sectional tiles
  in the pilot's browser (`VFR_Sectional` on tiles.arcgis.com), with a lines-only view if they don't load.
