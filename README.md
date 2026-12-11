# AniCrew: Setup To-Do List

Anime list site for you and your friends: MyAnimeList data, shared lists in Firebase, and MAL import/export.

## Files
| File | What it is | Upload to GitHub? |
|---|---|---|
| `index.html` | The whole website | Yes |
| `catalog.json` | Every anime on MAL (made by the script in step 3) | Yes |
| `README.md` | This to-do list | Yes |
| `.gitignore` | Keeps your MAL Client ID off GitHub | Yes |
| `build_catalog.py` | Builds `catalog.json` from MAL's official API | Optional |
| `firestore.rules` | Database security rules, pasted into Firebase | Optional |
| `mal_client_id.txt` | Made by the script; holds your Client ID | **No, never** |

---

## 1. Folder
- [ ] Put all the files in one folder, e.g. `C:\Users\Kidka\Downloads\Anicrew`
- [ ] Delete `catalog.partial.json` if it's there (left over from the old Jikan version)

## 2. Get a MAL Client ID
- [ ] Log in at **myanimelist.net**
- [ ] Go to **myanimelist.net/apiconfig** and click **Create ID**
- [ ] Fill in the form:
  - App Name: `AniCrew`
  - App Type: `web`
  - App Description: `Private anime list website for me and my friends to track and rate anime together`
  - App Redirect URL: `https://halolegend159.github.io/anicrew/`
  - Homepage URL: `https://halolegend159.github.io/anicrew/`
  - Logo / Privacy / Terms URLs: leave blank
  - Commercial / Non-Commercial: `non-commercial`
  - Name / Company Name: your name
  - Purpose of Use: `hobbyist`
- [ ] Check the agree box, then click **Submit**
- [ ] Click **Edit** next to AniCrew and copy the **Client ID** (not the secret)

## 3. Build the catalog
- [ ] Open the Anicrew folder, click the address bar, type `cmd`, and press Enter
- [ ] Run: `py build_catalog.py`
- [ ] When it asks, paste the Client ID (right-click pastes in cmd) and press Enter
- [ ] Wait about 1–2 minutes until it says **Done!** You now have `catalog.json`

## 4. Put it on GitHub
- [ ] github.com → **+** → **New repository** → name it `anicrew`, set it to **Public**, click **Create**
- [ ] Click **uploading an existing file**, then drag in `index.html`, `catalog.json`, `README.md`, `.gitignore`
- [ ] Click **Commit changes**

## 5. Turn on the website
- [ ] Repo → **Settings** → **Pages**
- [ ] Source: **Deploy from a branch**. Branch: **main**, folder **/ (root)**. Click **Save**
- [ ] Wait 1–2 minutes, then open `https://halolegend159.github.io/anicrew/`
- [ ] Check that Browse shows anime (it says **Local mode** for now; that's expected)

## 6. Set up Firebase
- [ ] **console.firebase.google.com** → **Create a project** → name `anicrew`, Analytics off, click **Create**
- [ ] **Build → Authentication → Get started** → **Google** → **Enable**, pick your support email, click **Save**
- [ ] Authentication → **Settings** tab → **Authorized domains** → **Add domain** → `halolegend159.github.io`
- [ ] **Build → Firestore Database → Create database** → any US location → **production mode** → **Create**
- [ ] Firestore → **Rules** tab → delete everything, paste all of `firestore.rules`, click **Publish**
- [ ] **Gear icon → Project settings** → **Your apps** → **`</>`** (Web) → nickname `anicrew` → **Register app** (Hosting unchecked)
- [ ] Keep the `firebaseConfig` page open; you need the 6 values next

## 7. Connect the site to Firebase
- [ ] Open `index.html` in Notepad or VS Code
- [ ] Near the top of the script, replace each `PASTE...` value with the matching Firebase value (keep the quotes)
- [ ] Save, then in the GitHub repo use **Add file → Upload files** → `index.html` → **Commit changes**
- [ ] Wait about a minute, refresh the site, and you should see **Sign in with Google**

## 8. Import your MAL list
- [ ] **myanimelist.net/panel.php?go=export** → **Anime List** → **Export** (downloads a `.xml.gz`)
- [ ] On your site: **Import / Export** → choose that file (no need to unzip)

## 9. Invite friends
- [ ] Send them the link. They sign in with Google, show up on the **Crew** tab, and can import their own MAL lists
- [ ] *(Optional, friends-only)*: in `firestore.rules`, swap in the commented email-allowlist line, list everyone's emails, and paste and publish it in Firebase again

---

## Later
- **Refresh MAL scores and new shows:** run `py build_catalog.py` again, then upload the new `catalog.json`
- **Send your list back to MAL:** site → **Import / Export → Download MAL import file** → **myanimelist.net/import.php** → **MyAnimeList Import** → choose the file → **Import Data**

## Troubleshooting
- **Opening `index.html` by double-clicking doesn't work:** browsers block it from loading the catalog. Use the GitHub link, or run `py -m http.server` in the folder and go to `localhost:8000`
- **Sign-in popup fails:** step 6's authorized domain is missing
- **Script says MAL rejected the Client ID:** re-copy it from myanimelist.net/apiconfig (it asks again next run)
- **Pop-up says "No synopsis available":** synopses load from Jikan, which is sometimes down; everything else still works
