# FocusPulse — App Context & KPI Targets

> Seed placeholder consumer subscription app (`[ASSUMED]` default from `docs/plan.md`). Update this file to retarget the entire agent system to a different mobile app.

## Product Overview
- **App Name:** FocusPulse
- **Category:** Productivity / Focus & Digital Wellbeing
- **Platforms:** iOS (`com.focuspulse.ios`) & Android (`com.focuspulse.android`)
- **One-Line Pitch:** Start a 25- or 50-minute focus session in one tap and automatically shield distracting apps until the timer ends.
- **Core Differentiator:** Frictionless session setup (no multi-screen onboarding or complex schedules required) paired with forgiving focus streaks that reward recovery instead of punishing missed days.

## Core Features
1. **One-Tap App Shield:** Native iOS Screen Time API and Android Accessibility blocking for selected social/video apps during active sessions.
2. **Adaptive Pomodoro Timer:** Preset 25/5, 50/10, or custom deep-work blocks with automatic break reminders that preserve flow state.
3. **Recovery-First Streaks:** Tracks weekly deep-work hours rather than fragile daily streaks, avoiding the guilt spiral that causes users to quit timer apps.
4. **Pause Friction Prompt:** Brief 3-second breathing check before unlocking a blocked app mid-session, cutting autopilot opens without locking users out in emergencies.
5. **Lightweight Background Footprint:** Low-battery timer engine with zero persistent GPS or heavy cloud polling.

## Monetization & Offer
- **Free Trial:** 7-day free trial (explicitly disclosed before charge)
- **Monthly Plan:** `$9.99 / month`
- **Annual Plan:** `$59.99 / year` (`$4.99 / month` effective, save 50%)
- **Primary Conversion Event:** `start_trial` (with downstream `d7_paid_conversion` optimization)

## Paid UA KPI Targets
| Metric | Android Target | iOS Target | Notes |
| --- | --- | --- | --- |
| **Target CPI** | `<= $2.50` | `<= $4.00` | Blended across Meta + Google UAC |
| **Target D7 ROAS** | `>= 35%` | `>= 35%` | Net subscription revenue within 7 days of install |
| **3s Hook Rate (Meta Video)** | `>= 30%` | `>= 30%` | `video_3s_views / impressions` |
| **Hold Rate (15s ThruPlay)** | `>= 12%` | `>= 12%` | Secondary creative diagnostic |
| **Trial-to-Paid Rate** | `>= 28%` | `>= 28%` | Monitored post-install in cohort exports |
| **SKAN Min Volume (iOS)** | N/A | `>= 40 installs/day` | Required per campaign for reliable SKAN signal |

## Active Geos & Channels
- **Primary Geos:** United States (`US`), Canada (`CA`), United Kingdom (`UK`)
- **Channels:** Meta Ads (Reels/Feed UGC Video + Static) and Google UAC (App Campaigns across iOS & Android)
