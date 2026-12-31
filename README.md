# launch-data

A trimmed copy of the upcoming launch schedule for the Azimuth app, so its users don't each send requests to The Space Devs.

The data comes from [Launch Library 2 by The Space Devs](https://thespacedevs.com/llapi). If you want launch data for your own project, please use their service: it is free, complete and documented. This copy exists only for one app and can change without notice.

- `build.py` fetches the next 30 and last 15 launches, keeps only the fields the app reads, and leaves out all images.
- A Cloudflare timer starts the workflow every 20 minutes, at 11, 31 and 51 past the hour. It publishes `launches.json` with GitHub Pages. That is 6 requests an hour, under the free limit of 15.
- If the service asks us to wait, or the result looks wrong, the last good copy stays live. The app goes to The Space Devs itself when the copy is over 90 minutes old.

## Setup

1. In the repository settings, under Pages, set the source to **GitHub Actions**.
2. Run **Publish launch schedule** once from the Actions tab.
3. Optional: add a Launch Library key as the `LL_KEY` secret if shared addresses hit the free limit.

The timer uses a GitHub token. If runs stop appearing under Actions, check that the token hasn't expired. You can always run the workflow by hand from the Actions tab.
