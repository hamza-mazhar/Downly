# Chrome Web Store listing

Upload `store/downly-store.zip` (make it with `python3 store/build.py`). Copy the texts below into the form.

## Store listing tab

**Title and summary:** taken from the package.

**Description:**

> Save the video or photo you are looking at, free and without an account.
>
> Point at a video and click the small Downly icon in its corner. The Downly website opens with the link filled in, and the best quality it can offer starts downloading by itself. You can also pick another quality, save only the sound as MP3, or cut out a short clip there.
>
> HOW IT WORKS
> - On a page with a video: point at the video and click the icon.
> - On a page with photos: click Downly in the toolbar, then Download from this page, and choose the photos to save.
> - On Google Photos: open your own photo or video and click the icon. The original file saves directly to your computer.
> - Turn the icon off or on at any time with the switch in the Downly menu.
> - Shortcut for the menu: Alt+Shift+D.
>
> PRIVACY
> Nothing is sent until you click. A click sends only the link of that page or video to the Downly website. No tracking, no ads and no browsing history.
>
> GOOD TO KNOW
> - YouTube is not supported.
> - Posts that need a login, and copy-protected videos, cannot be saved.
> - Files can be up to 200 MB, so a long video may save in a lower quality.
> - The first download after a quiet period can take about a minute to start.
>
> Only save content that you own or have permission to use.

**Category:** Tools. **Language:** English.

**Images:** `store/screenshot-1.png`, `store/screenshot-2.png`, `docs/photos.png` (1280×800), `store/promo.png` (440×280). The icon is in the package.

**Homepage:** https://downly-eqvx.onrender.com/
**Support:** https://downly-eqvx.onrender.com/contact

## Privacy tab

**Single purpose:** Save the video or photo the user is looking at, by opening its link on the Downly website or, on Google Photos, by starting the site's own download.

**activeTab:** Reads the address of the current tab when the user opens the Downly menu, so that this address can be opened on the Downly website.

**storage:** Remembers whether the user turned the icon on or off. Nothing else is stored.

**Host access (content script on all websites):** Videos can be on any website. The script finds the video under the pointer and shows a button on it. It reads the link only after the user clicks the button, and it collects nothing in the background.

**Remote code:** No.

**Data usage:** Tick "Web history", because a click sends one page address to the Downly website. Tick nothing else. All three statements below it can be certified: the address is not sold, not used for anything else and not used for credit decisions.

**Privacy policy:** https://downly-eqvx.onrender.com/privacy
