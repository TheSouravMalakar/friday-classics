# Friday Classics: every episode, in one list

An unofficial website listing every **Friday Classics** audio story from the
[Mirchi Bangla YouTube channel](https://www.youtube.com/@MirchiBangla). It keeps itself up to date.

## How it stays up to date

Every day at 01:17 Bangladesh time, GitHub runs a small program (`scripts/update.py`) that:

1. looks at the channel's newest uploads,
2. picks out the ones whose title or description mentions *Friday Classics* or *World Classics*,
3. works out the story name, writer and category from the title,
4. adds them to `data/episodes.json` and republishes the website.

New episodes come out on Fridays, so you will usually see the list change every Saturday.
You don't need to do anything.

## Fixing a wrong entry

The program reads names from video titles, so now and then it may get a writer or story wrong.

1. Open [`data/corrections.txt`](data/corrections.txt) and click the pencil icon to edit it.
2. At the bottom, add one line per fix, for example:
   ```
   Atithi | writer | Rabindranath Tagore
   ```
   That is: the story name exactly as the website shows it, then what to change
   (`writer`, `story`, `category` or `date`), then the correct value. To hide an episode: `Atithi | remove`
3. Click **Commit changes**, then **Commit changes** again. The website updates about 2 minutes later.

To undo a fix, delete its line. If a line can't be used (a misspelt story name, for example), nothing breaks:
the reason is shown under **Actions**, in the newest "Update the episode list" run.

## Running it right now

Go to the **Actions** tab, choose **Update the episode list**, then click **Run workflow**.

## Optional: a YouTube key, for exact durations and extra reliability

Without a key, the program reads the channel's public feed, which only shows the 15 newest uploads.
That is why it checks every day. A free YouTube key lets it look back several weeks and always get durations.

1. Go to <https://console.cloud.google.com/>, create a project, then open **APIs & Services → Library**
   and enable **YouTube Data API v3**.
2. Open **APIs & Services → Credentials → Create credentials → API key**, and copy the key.
3. In this repository, go to **Settings → Secrets and variables → Actions → New repository secret**.
   Name it `YT_API_KEY` and paste the key.

The free allowance is far more than this site uses, so no billing is needed.

## If something goes wrong

GitHub emails you if a daily check fails. Open the **Actions** tab to see what happened. A one-off failure
(YouTube being slow) fixes itself the next day.

GitHub pauses scheduled jobs in repositories that have had no changes for 60 days. New episodes keep the
repository active, but if the show takes a long break, go to **Actions** and click **Enable workflow** when it returns.

## Files

| File | What it is |
| --- | --- |
| `index.html` | The website page |
| `data/episodes.json` | The list of episodes |
| `data/corrections.txt` | Your corrections |
| `scripts/update.py` | The program that finds new episodes |
| `tests/` | Checks that run before every update |
| `.github/workflows/update.yml` | The daily schedule |

The stories, recordings and the Friday Classics name belong to Radio Mirchi. This site only links to their videos.
