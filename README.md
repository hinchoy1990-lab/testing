# Pose Party

A party game for an annual gathering. The host posts one photo of a pose. Each person opens the site on their own phone, from a link or a QR code, and sends a photo of themselves copying it. The party computer scores how close the body pose is, from 1% to 100%, and ranks everyone.

Players only see a confirmation that the photo was received. They do not see a percentage, a rank, or anyone else's entry. The host unlocks a private page with a PIN and sees the ranking, each score, and each photo beside the reference pose.

Scoring runs on the computer that hosts the game, with a pose model included in this folder. Photos are not sent to a cloud service.

## Run it at the venue

You need Python 3.11 or newer. On a Mac, Python from python.org is enough. On Linux, install the graphics library MediaPipe uses:

```bash
sudo apt install python3-venv python3-pip libegl1 libgl1 libgles2
```

Then, on the laptop that will stay on all evening:

```bash
./run.sh --pin 888888 --title "Annual Party"
```

On Windows, from the same folder:

```bat
py -3 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python server.py --pin 888888 --title "Annual Party"
```

The window prints two addresses. Open the **Host** address on that laptop. Phones use the **Players** address.

1. On the host page, upload one full-body reference photo. If the pose can't be read, you'll be asked for another photo. Nothing is scored until this photo is accepted.
2. Show the QR code. There is a **Hide ranking** button so a projector can show the join code without showing scores.
3. People enter a name, take or choose a photo, and send it. Their phone says the photo was received. That is all they see.
4. The ranking on the host page updates on its own. Tap a name to put their photo next to the reference. Gold marks joints that landed close. Amber is a bit off. Pink is different. A note appears when left and right were swapped and that was the closer match.
5. When the night is over, **Clear ranking** deletes the photos. **Reset pose** also removes the reference. **Lock** hides the desk until the PIN is entered again. Shutting this window stops the game. Starting it again keeps the photos and the PIN.

The PIN is saved in the `data` folder. It is not printed again. To choose a new one, stop the game and delete that folder.

### Wi-Fi

Phones have to reach the laptop. Put them on the same network.

Guest Wi-Fi often blocks phones from seeing each other or a laptop. If the QR code loads and then fails, use a phone hotspot: the laptop joins the hotspot, and everyone else joins it too. A small travel router works the same way.

`http://` is enough on the laptop. The camera button opens the phone camera without a security certificate. Adding the site to the home screen is optional.

### 今晚點開

1. 部電腦同大家用同一個 Wi-Fi。訪客網絡如果會隔離裝置，就改用手機熱點。
2. 行 `./run.sh --pin 888888 --title "週年派對"`。
3. 電腦開「Host」嗰條地址，上載一張全身參考相。
4. 用二維碼俾大家掃。參加者只會見到「收到」，唔會見到分數。
5. 分數同排名只喺司儀頁，要密碼先入到。

## Host it at a fixed public address

Use this when people should join from mobile data or any Wi-Fi, not only the venue network. The steps below are for [Render](https://render.com). You need a Render account. This project does not create one, and it does not deploy itself.

Render gives the service an `https://….onrender.com` address and terminates TLS at its proxy. The app listens on the `PORT` Render sets, and reads `X-Forwarded-Proto` so the QR code and the player link are that public `https` address. They are not a LAN IP.

### What you set

| Variable | Role |
| --- | --- |
| `PORT` | Port to listen on. Render sets this. Locally it defaults to 8080. |
| `POSE_PARTY_PIN` | Host PIN. 4 to 32 characters. A 4-character PIN still works. |
| `POSE_PARTY_TITLE` | Name on the player page. Optional. |
| `POSE_PARTY_DATA` | Folder for the PIN, the reference photo, and player photos. |

The start command is `python server.py`. The Dockerfile installs the MediaPipe libraries (`libegl1`, `libgl1`, `libgles2`, and the image libraries next to them) and already runs that command. `./run.sh` remains the laptop command.

Railway or Fly can build this same Dockerfile. Set the variables above and mount a volume at `POSE_PARTY_DATA`. Their prices and disks were not checked.

`render.yaml` in this folder is a Render Blueprint: a Docker web service, health check `/api/public`, PIN prompted in the dashboard, and a 1 GB disk mounted at `/var/data`.

### Deploy on Render

1. Put this project in a Git repository Render can read.
2. In the Render dashboard, create a Blueprint and point it at that repository. Render reads `render.yaml`.
3. When asked for `POSE_PARTY_PIN`, type the host PIN (4 characters is allowed).
4. After the deploy is live, open `https://YOUR-SERVICE.onrender.com/host`, upload the reference pose, and share the QR code on that page.

The Blueprint uses Render's **Starter** plan because a persistent disk can only be attached to a **paid** web service. Render's docs say free web services cannot have a persistent disk, and they also spin down after 15 minutes without traffic ([Deploy for Free](https://render.com/docs/free), [Persistent Disks](https://render.com/docs/disks)). Disk storage itself is billed per GB.

### If there is no persistent disk

Photos, scores, and the PIN are files in `POSE_PARTY_DATA`. On a laptop that folder is `data/` next to the program, and it survives a restart. On a host with only an ephemeral disk, Render deletes those files whenever the service restarts, redeploys, or spins down. The next launch has no PIN and no photos. Set the PIN again with `POSE_PARTY_PIN` (or the host page) and upload the reference pose again. Attach the disk in `render.yaml`, mounted at the same path as `POSE_PARTY_DATA`, to keep them.

Wrong PINs are counted per client. Behind the proxy that is the address in `X-Forwarded-For`, not the proxy's own address, so one guest cannot lock everyone else out. Eight wrong tries from the same address pause that address for a minute. The PIN can still be 4 characters. On a public URL a short PIN can be guessed slowly. Use a longer one if you want, but the game will not demand it.

## What the percentage means

The number is not the pose model's confidence, and it is not a guess. The same photo compared with itself scores **100%**.

The model finds 33 body landmarks. Both poses are centered on the hips and scaled so the torso is the same length. Standing to the left, or further from the camera, does not by itself lower the score. The pose is not rotated: a strong lean is part of the pose, and a tilted camera counts the same way.

Each shared arm, leg, and torso segment becomes an angle. The joints are also compared by where they sit, in units of torso length. Left and right are tried both ways, and the closer one is kept, so copying the photo as a mirror still counts. Face, clothes, and background are not compared.

Those two errors become one similarity:

```text
similarity = 0.64 * exp(-(angleDegrees / 62) ^ 1.25)
           + 0.36 * exp(-(jointDistance / 0.72) ^ 1.15)
percent    = clamp(round(similarity * 100), 1, 100)
```

`angleDegrees` is the weighted average of how far each bone's direction disagrees. `jointDistance` is the weighted average distance between matched joints after the torso is lined up. Zero error is exactly 100%. The curve stays high for a close copy and falls off for a different pose. Anything that would round below 1 is shown as 1%.

Checked with real photos:

| Comparison | Result |
| --- | --- |
| Same photo, detected twice | 100% |
| Same photo, made brighter | 99% |
| Same pose, smaller and shifted in the frame | about 89% |
| Two casual standing poses | about 83% |
| Arms overhead versus arms stretched out to the side | about 36% |
| Casual standing versus a warrior pose with the arms out | 39% |

If either photo has no usable person, or the body is cut off, that photo is refused and no percentage is stored.

A repeated nickname keeps the closer of the two photos. The phone is told only that the photo was received, either way.

## What the host page stores

The data folder holds the reference photo, each kept player photo, the landmarks, and the scores. On a laptop that is `data/`. On a public host it is whatever `POSE_PARTY_DATA` points at. Photos are re-saved as JPEGs, so the phone's location metadata is dropped. They stay until the host clears them. They are not sent to a separate storage service.

A player's browser is never given scores, ranks, landmarks, or other people's photos. Those requests answer only after the host PIN, and the player page's script does not contain the scoring math. The pose model file is not served to phones.

The PIN is stored as a salted hash. Eight wrong tries from the same client address pause for a minute. Don't project the host page while it is unlocked.

## Limits

- One person per photo. The most prominent body is the one that's read.
- The score is the pose in the flat photo. An arm pointing at the camera can look like an arm at the side. Match the reference camera angle when you can.
- A tiny person in a large frame is hard for the model. Come close enough that the body is easy to see, with head, arms, and legs in frame.
- Very similar casual stances score close together. A clearly different pose does not.
- The host laptop does the scoring, one photo at a time. A burst of uploads waits in line. Each one is usually well under a second after the model has loaded.
- HEIC from an iPhone is accepted when the computer can read it. If a photo is refused as unreadable, shoot again or pick a JPEG.

## Tests

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests
```

The photo fixtures are Pexels images used only to check scoring: a warrior II pose by Polina Tankilevitch, and a standing pose by Pavel Danilyuk.

The pose model is Google's MediaPipe Pose Landmarker (lite), Apache-2.0. Fraunces and Outfit are used under the SIL Open Font License.
