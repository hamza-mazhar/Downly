"""Page text. Each tool page answers one search need with its own words."""

FAQ = [
    ("Which quality will I get?", "The best one the source offers. If a video was uploaded in 1080p, 4K will not appear."),
    ("Can I save every photo on a page?", "Yes. Select the ones you want and save them together as one ZIP."),
    ("Which links do not work?", "Private or login-only posts, copy-protected video, live streams that are still running, and deleted posts."),
    ("Does it work with YouTube?", "Usually not on this website, because YouTube blocks our server. It works well with the Internet Archive, Wikimedia Commons, TED and PeerTube."),
    ("Is it legal to download?", "Only save content you own, have permission to use, or may legally keep. Each platform’s terms also apply."),
]

TOOLS = {
    "image-downloader": {
        "name": "Image downloader", "nav": "Images", "icon": "img", "tab": "images",
        "title": "Image downloader: save photos from a link in full size",
        "description": "Paste a page link to find its photos, largest version first. Check the pixel size, pick the ones you want and save them as one ZIP.",
        "h1": "Download images from any public page",
        "lead": "Paste a page or image link. We find the photos and put the largest first.",
        "about": ("How we find the largest version", [
            "Websites often show a small copy of a photo and keep a bigger one behind it. We check the versions each page lists, measure their real pixel size and offer the largest.",
            "Pictures with a side under 200 pixels are hidden, because they are usually icons.",
        ]),
        "more": [
            ("How many pixels you need", [
                "For a website or a message, a photo that is 1600 pixels wide is usually enough. A sharp print needs about 300 pixels per inch, so a 15 × 10 cm print needs roughly 1800 × 1200 pixels, and an A4 page about 3500 × 2500.",
                "The number of pixels is shown on each photo, so you can check it before you save.",
            ]),
            ("Before you use a photo", [
                "A photo that everyone can see is not free to use. Look for a licence or ask the photographer. For photos with clear licences, try Wikimedia Commons, or public collections such as the one from NASA.",
            ]),
        ],
        "faq": [
            ("Why is the photo smaller than I expected?", "The site did not offer a bigger copy we could reach. We never enlarge photos, because that adds no detail."),
            ("Why are some photos missing?", "Some pages load photos only after you scroll or log in. We read the page as it first arrives."),
            ("Which file types can I save?", "JPG, PNG, WebP, AVIF and GIF. We keep the original file unchanged."),
        ],
    },
    "video-downloader": {
        "name": "Video downloader", "nav": "Video", "icon": "film", "tab": "video",
        "title": "Video downloader: save public videos with sound, up to 4K",
        "description": "Paste a public video link, see every quality with its file size, and save it with sound. Up to 4K or 8K when the source has it.",
        "h1": "Download public videos in full quality",
        "lead": "Paste a link, check the sizes and save the video with sound.",
        "about": ("Which quality to choose", [
            "The best quality is selected for you. Choose 1080p if the file must play on every phone, TV and computer.",
            "Files above 1080p often use newer video formats. If one does not open in your player, try VLC or choose 1080p.",
        ]),
        "more": [
            ("How much space a video needs", [
                "The size depends on the length and on the source. Ten minutes in 1080p often take 100 to 300 MB, and 4K can take several times as much. We show the size of each quality before you download, when the source tells us.",
                "For a phone, 720p is usually enough and saves a lot of space. For a television or for editing, take the best quality.",
            ]),
            ("If a link does not work", [
                "First open the link in a private browser window. If you see a login page there, we cannot open it either.",
                "Copy the link of the video itself, not of a channel, a search or a playlist. Some large platforms also block servers like ours, and then the same link may work again on another day.",
            ]),
        ],
        "faq": [
            ("Why is 4K missing?", "We list only the sizes the source offers. A video uploaded in 1080p has no 4K version."),
            ("Does the file include sound?", "Yes. Many sites store picture and sound separately, and we join them for you."),
            ("Can I download a playlist?", "No. Open one video and paste its link."),
        ],
    },
    "thumbnail-downloader": {
        "name": "Thumbnail downloader", "nav": "Thumbnails", "icon": "cover", "tab": "cover",
        "title": "Thumbnail downloader: save a video’s cover image",
        "description": "Paste a video link and save its cover image in the largest size the source has. Check the pixel size before you download.",
        "h1": "Download a video’s thumbnail",
        "lead": "Paste a video link to get its cover image in the largest size available.",
        "about": ("What size you will get", [
            "We measure each cover image the video offers and show the largest one with its real pixel size.",
            "For many videos that is 1280 × 720. Some have a larger one.",
        ]),
        "faq": [
            ("Which file type is it?", "The type the source uses, usually JPG or WebP. The type is shown next to the size."),
            ("Can I reuse a thumbnail?", "Thumbnails are protected by copyright like any photo. Ask the owner before you publish one."),
        ],
    },
    "video-to-mp3": {
        "name": "Video to MP3", "nav": "Audio", "icon": "note", "tab": "audio",
        "title": "Video to MP3: save the sound from a video link",
        "description": "Paste a public video link and save only the sound as an MP3 file, at 320 or 128 kbps.",
        "h1": "Turn a video link into MP3",
        "lead": "Save only the sound, for talks, lessons and your own recordings.",
        "about": ("320 or 128 kbps", [
            "Choose 320 kbps to keep as much detail as the source has. Choose 128 kbps for speech or when space is short.",
            "MP3 cannot add quality that the source does not have, so 320 kbps is a ceiling and not a promise.",
        ]),
        "faq": [
            ("How big is the file?", "About 2.4 MB per minute at 320 kbps and about 1 MB per minute at 128 kbps."),
            ("Can I save only part of the sound?", "Not yet. The trimmer currently saves video clips."),
        ],
    },
    "caption-downloader": {
        "name": "Caption downloader", "nav": "Captions", "icon": "text", "tab": "captions",
        "title": "Caption downloader: save subtitles as SRT, VTT or text",
        "description": "Paste a video link and save its captions as SRT, VTT or plain text. Works when the video has captions.",
        "h1": "Download captions from a video",
        "lead": "Get the captions as a subtitle file, or as plain text to read and quote.",
        "about": ("SRT, VTT or TXT", [
            "SRT works in most video players and editors. VTT is made for web pages.",
            "TXT removes the times and repeated lines, so you can read or translate the words.",
        ]),
        "faq": [
            ("Why are there no captions?", "The video has none. We list what the source provides and do not create captions."),
            ("What does “automatic” mean?", "A computer wrote those captions, so expect mistakes in names and unusual words."),
        ],
    },
    "video-trimmer": {
        "name": "Video trimmer", "nav": "Trim", "icon": "cut", "tab": "trim",
        "title": "Video trimmer: save one part of a video from a link",
        "description": "Paste a public video link, set a start and end time, and save only that part without losing quality.",
        "h1": "Save only the part you need",
        "lead": "Paste a video link, set the start and end, and download the clip.",
        "about": ("Why a clip can start slightly early", [
            "We cut the video without compressing it again, so the quality stays the same. Such a cut can only begin at certain frames.",
            "Your clip may start a few seconds before the time you set.",
        ]),
        "faq": [
            ("How do I write the time?", "As minutes and seconds, such as 1:30, or with hours, such as 1:02:15."),
            ("Is a short clip faster?", "Only the last step is. We fetch the full video first and then cut it."),
        ],
    },
}

# Pages for sites that were tested on the live server. Add one only after a real download from there works.
GUIDES = {
    "internet-archive-video-downloader": {
        "name": "Internet Archive downloader", "nav": "Internet Archive", "icon": "film", "tab": "video",
        "title": "Internet Archive video downloader: save from archive.org",
        "description": "Paste an archive.org link to save an old film, lecture or recording as a video file or MP3. See each size first. No account needed.",
        "h1": "Download videos from the Internet Archive",
        "lead": "Paste an archive.org link, compare the sizes and save the film or its sound.",
        "about": ("Which archive.org links work", [
            "Use the address of an item page. It starts with archive.org/details/ and then has the name of the item. You can copy it from the address bar while the film is open.",
            "An item often holds the same film in several files, such as a large original and a smaller MP4. We list one choice for each picture height, so you do not have to compare the file names yourself.",
        ]),
        "more": [
            ("When to use the Archive’s own download list", [
                "The item page has a section called Download options. Use it when you want every file of an item, the untouched original or a torrent.",
                "Downly is quicker when you want one file that plays, only the sound as MP3, or a short clip from a long film.",
            ]),
            ("Check the rights first", [
                "Many films there are in the public domain or have a Creative Commons licence, but not all of them. Look for the line called Usage on the item page before you publish or edit a film.",
            ]),
        ],
        "faq": [
            ("Why does the film look soft?", "Many old films were scanned at a low resolution. We save what the Archive has and do not enlarge it."),
            ("An item has several episodes. Which one do I get?", "The first one. For another episode, use the download list on the item page."),
            ("Can I save books or software?", "No. Downly saves video, sound and photos. Use the download list on the item page for other files."),
        ],
    },
    "wikimedia-commons-downloader": {
        "name": "Wikimedia Commons downloader", "nav": "Wikimedia Commons", "icon": "film", "tab": "video",
        "title": "Wikimedia Commons downloader: save videos and photos",
        "description": "Paste a Wikimedia Commons file link to save a video in the size you need, or a photo in its original size. Free, with no account.",
        "h1": "Download videos and photos from Wikimedia Commons",
        "lead": "Paste a link to a file page. Choose a video size, or save the original photo.",
        "about": ("Which Commons links work", [
            "Open the file page and copy its address. It contains /wiki/File: and then the file name.",
            "For a video, Commons keeps the original and several smaller copies. The original can be several gigabytes, so compare the sizes before you choose. For a photo, we look for the original and not the small preview.",
        ]),
        "more": [
            ("How to credit a file", [
                "Most files on Commons are free to use, even in commercial work, but many licences ask you to name the author. The file page shows the author, the licence and a ready-made credit line.",
                "Keep a note of the file page address next to your download. It is the easiest way to prove the licence later.",
            ]),
            ("If the video does not open", [
                "Commons uses WebM files, because that format is free of patents. Current browsers and VLC play WebM. Some older video editors do not, and then you need to convert the file first.",
            ]),
        ],
        "faq": [
            ("Can I get an MP4?", "Usually not. Commons offers its videos as WebM, and we keep the quality as it is."),
            ("Can I download a whole category?", "No. Paste the link of one file at a time."),
            ("Is everything on Commons free to use?", "The files have a free licence or are in the public domain, but the conditions differ. Read the licence on each file page."),
        ],
    },
    "ted-talk-downloader": {
        "name": "TED talk downloader", "nav": "TED talks", "icon": "film", "tab": "video",
        "title": "TED talk downloader: save a talk with subtitles or as MP3",
        "description": "Paste a TED talk link to save the video, only the sound as MP3, or the subtitles in one of its languages. For watching offline.",
        "h1": "Download TED talks for offline viewing",
        "lead": "Paste a ted.com link to save the talk, its sound or its subtitles.",
        "about": ("Video, sound or subtitles", [
            "Use the address of the talk on ted.com. It contains /talks/ and then the name of the speaker and the talk.",
            "Choose Video for the talk itself. Choose Audio for an MP3 that you can hear on a walk. Choose Captions to save the subtitles in one of the languages that volunteers have translated.",
        ]),
        "more": [
            ("Useful for language learning", [
                "Save the subtitles as plain text in English and again in your own language. You can then read both next to each other before you watch the talk.",
                "Save them as SRT if your video player should show them. Give the video and the SRT file the same name and keep them in one folder.",
            ]),
            ("What TED allows", [
                "TED shares most talks under a Creative Commons licence for non-commercial use without changes. Watching a talk offline or showing it in a lesson usually fits. Selling it, editing it or uploading it again does not. TED’s usage policy has the exact rules.",
            ]),
        ],
        "faq": [
            ("Are the subtitles inside the video file?", "No. Save them separately under Captions and open them in your player."),
            ("Do TEDx talks work?", "Only when the talk has its own page on ted.com. Many TEDx talks are only on YouTube."),
            ("Why is my language missing?", "Nobody has translated that talk yet. We list every language TED offers for it."),
        ],
    },
    "peertube-video-downloader": {
        "name": "PeerTube downloader", "nav": "PeerTube", "icon": "film", "tab": "video",
        "title": "PeerTube video downloader: save from any public server",
        "description": "Paste a link from a PeerTube server to save the video with sound or as MP3. Works with public videos, and shows each size first.",
        "h1": "Download videos from PeerTube",
        "lead": "Paste a video link from a public PeerTube server and choose the size.",
        "about": ("Which PeerTube links work", [
            "PeerTube is not one website. Many people and groups run their own server, and each has its own address. Copy the link from the page where the video plays. It usually contains /w/ or /videos/watch/.",
            "Large servers are recognised at once. If a small one is not, try the link of the same video on the server where it was first published.",
        ]),
        "more": [
            ("When there is already a download button", [
                "Many PeerTube videos have their own Download button under the player, in the menu with the three dots. The author decides whether to show it.",
                "If it is missing, the author may not want copies. Ask before you save or share the video. Downly is most useful when you want only the sound or a short clip.",
            ]),
            ("Be kind to small servers", [
                "Many servers are paid for by volunteers. Choose the size that you need, not always the largest one, and save a video once instead of several times.",
            ]),
        ],
        "faq": [
            ("Can I save a private or internal video?", "No. We can only open videos that everyone can see without an account."),
            ("Can I download a channel or playlist?", "No. Paste the link of one video at a time."),
            ("Why is the sound file so much smaller?", "It has no picture. An MP3 at 128 kbps needs about 1 MB per minute."),
        ],
    },
}

LEGAL = {
    "copyright": {
        "title": "Copyright claims", "description": "How to report a link that infringes your copyright.",
        "sections": [
            ("Our position", ["We respect copyright. Visitors may only save content they own, have permission to use, or may legally keep.",
                              "We do not keep a library. A file stays on our server for up to 20 minutes after it is ready, and then it is deleted."]),
            ("Report a link", ["Send us the exact link, proof that you own the rights or act for the owner, your name and contact details, and a statement that your claim is accurate.",
                               "When a claim is valid, we block the link."]),
        ],
        "contact": True,
    },
    "terms": {
        "title": "Terms of use", "description": "The rules for using this website.",
        "sections": [
            ("What you may do", ["Use this site to save public content that you own, have permission to use, or may legally keep.",
                                 "You are responsible for following copyright law and the terms of the site a link comes from."]),
            ("What you may not do", ["Do not use this site to infringe anyone’s rights, to get around copy protection or logins, or to overload the service with automated requests."]),
            ("No guarantee", ["Other websites change often, so a link that works today may fail tomorrow. We offer the service as it is."]),
        ],
    },
    "privacy": {
        "title": "Privacy", "description": "What this website stores and for how long.",
        "sections": [
            ("What we process", ["The link you paste, to fetch the file you asked for.",
                                 "Your IP address, held in memory for about an hour to limit how many downloads one visitor can start. Our hosting provider may also keep access logs."]),
            ("What we store", ["Finished files, for up to 20 minutes. We have no accounts and no tracking cookies.",
                               "Your light or dark choice is saved in your own browser."]),
            ("Browser extension", ["The Downly extension sends nothing until you click its icon. A click opens this website with the link of that page or video. If Downly also runs on your computer, the link opens there instead. On Google Photos, the icon starts Google's own download and sends us nothing. The extension does not collect your browsing history."]),
            ("Feedback", ["If you use the contact form, your message and the email address you give are sent to our inbox by the mail service Resend. We use them only to answer you."]),
            ("Other websites", ["Photo previews load directly from the website you pasted, so that website can see your IP address."]),
        ],
        "contact": True,
    },
    "contact": {
        "title": "Contact and feedback", "description": "Send feedback, report a problem or make a copyright claim.",
        "sections": [("Send feedback", ["Tell us what works and what does not. For a problem, include the link you pasted, what you chose and the message you saw."])],
        "form": True,
    },
}
