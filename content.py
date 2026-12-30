"""Page text. Each tool page answers one search need with its own words."""

FAQ = [
    ("Which quality will I get?", "The best one the source offers. If a video was uploaded in 1080p, 4K will not appear."),
    ("Can I save every photo on a page?", "Yes. Select the ones you want and save them together as one ZIP."),
    ("Which links do not work?", "Private or login-only posts, copy-protected video, live streams that are still running, and deleted posts."),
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
