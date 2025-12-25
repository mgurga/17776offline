from collections import OrderedDict
import os, urllib.request, glob
from ebooklib import epub
from bs4 import BeautifulSoup
from pathlib import Path

TEMP_DIR = "temp"
BASE_URL = "https://www.sbnation.com/a/17776-football/"
PATH_TITLE_MAP = [
    ["chapter-1", "Chapter 1: Please answer me."],
    ["outside-seward-nebraska", "Chapter 2: Outside Seward, Nebraska."],
    ["what-is-this-video", "Chapter 3: What is this? (Video)"],
    ["nashville-tennessee-west-virginia", "Chapter 4: Nashville, Tennessee. West Virginia."],
    ["what-are-nanos-video", "Chapter 5: What are nanos? (Video)"],
    ["page-arizona", "Chapter 6: Page, Arizona."],
    ["we-perpetually-hang-out-video", "Chapter 7: We perpetually hang out. (Video)"],
    ["bee-nebraska", "Chapter 8: Bee, Nebraska."],
    ["you-know-what-nevermind-video", "Chapter 9: You know what, nevermind. (Video)"],
    ["denver-colorado", "Chapter 10: Denver, Colorado."],
    ["intermission-part-1", "Chapter 11: Intermission, part 1."],
    ["intermission-part-2", "Chapter 12: Intermission, part 2."],
    ["intermission-part-3", "Chapter 13: Intermission, part 3."],
    ["intermission-part-4", "Chapter 14: Intermission, part 4."],
    ["i-don-t-know-video", "Chapter 15: I don't know. (Video)"],
    ["denali-alaska-chicago-illinois", "Chapter 16: Denali, Alaska. Chicago, Illinois."],
    ["no-no-no-no-no-no-video", "Chapter 17: No no no no no no. (Video)"],
    ["livermore-california", "Chapter 18: Livermore, California."],
    ["eulogy-video", "Chapter 19: Eulogy. (Video)"],
    ["louisville-kentucky", "Chapter 20: Louisville, Kentucky."],
    ["let-s-not-do-this-again-video", "Chapter 21: Let's not do this again. (Video)"],
    ["homer-nebraska", "Chapter 22: Homer, Nebraska."],
    ["i-have-to-see-it-video", "Chapter 23: I have to see it. (Video)"],
    ["new-york-city", "Chapter 24: New York City."],
    ["night", "Chapter 25: Night."]
]

chapter_paths = []
for path_title in PATH_TITLE_MAP:
    chapter_paths.append(path_title[0])

if not Path(f"{TEMP_DIR}/").exists():
    os.mkdir(TEMP_DIR)
print("entering temp directory")
os.chdir(TEMP_DIR)

def download(url: str, out: Path):
    # TODO: show progressbar
    urllib.request.urlretrieve(url, filename=out)

# download html
print("downloading html... ", end="")
if not Path(f"html").exists(): # avoid redownloading html
    os.mkdir("html")
    print()
    for path in chapter_paths:
        print(f"saving chapter: {path}")
        download(f"{BASE_URL}{path}", Path(f"html/{path}.html"))
else:
    print("already exists")

# create styles.css
print("creating styles.css... ", end="")
styles = ""
if not Path("styles.css").exists():
    with open("html/chapter-1.html") as html:
        soup = BeautifulSoup(html, "html.parser")
        with open("styles.css", "w") as css:
            css.write(str(soup.style.text))
            styles = str(soup.style.text)
            print("done")
else:
    with open("styles.css", "r") as css:
        styles = css.read()
    print("already exists")

# download title image
print("downloading title image... ", end="")
if not Path("title.jpg").exists():
    download("https://cdn0.vox-cdn.com/uploads/chorus_asset/file/8357865/17776.jpg", Path("title.jpg"))
    print("done")
else:
    print("already exists")

# download images
print("downloading images...")
if not Path("images").exists():
    os.mkdir("images")
for chapter in chapter_paths:
    print(f"downloading images for chapter '{chapter}'")
    with open(f"html/{chapter}.html") as html:
        soup = BeautifulSoup(html, "html.parser")
        chapter_imgs = []
        
        # compile all image urls in a chapter
        for img_tag in soup.find_all("img"):
            try:
                chapter_imgs.append(img_tag["data-original"])
            except KeyError:
                chapter_imgs.append(img_tag["src"])
            except:
                print(f"could not get image source for: {img_tag}")

        # create chapter images folder if it does not exist
        if not Path(f"images/{chapter}").exists():
            os.mkdir(f"images/{chapter}")

            # download chapter images
            for img_url in chapter_imgs:
                filename = img_url.split("/")[-1]
                download(img_url, Path(f"images/{chapter}/{filename}"))
        else:
            print(f"    chapter images already downloaded")

# create epub
print("creating epub... ")
final_epub = epub.EpubBook()

final_epub.set_title("17776")
final_epub.add_author("Jon Bois")
final_epub.add_author("Spencer Hall", role="Editor")
final_epub.add_author("Elena Bergeron", role="Editor")
final_epub.add_author("Jon Bois", role="Designer")
final_epub.add_author("Tyson Whiting", role="Designer")
final_epub.add_author("Graham MacAree", role="Developer")
final_epub.set_language("en")
final_epub.spine = []

# add site and text styles
style_css = epub.EpubItem(file_name="style.css", media_type="text/css", content=styles)
final_epub.add_item(style_css)

site_style = """
h2 {
    color: white;
}
* {
    background-color: black;
}
"""
site_css = epub.EpubItem(file_name="site.css", media_type="text/css", content=site_style)
final_epub.add_item(site_css)

# add images folder
print("copying images... ", end="")
image_folder = epub.EpubItem("images", "images/")
final_epub.add_item(image_folder)
for img_folder in glob.glob("images/*"):
    final_epub.add_item(epub.EpubItem(img_folder, f"{img_folder}/"))
for img in glob.glob("images/*/*"):
    img_item = epub.EpubItem(f"{img.split(".")[0]}", f"{img}")
    img_item.set_content(open(img, "rb").read())
    final_epub.add_item(img_item)
print("done")

# create cover
final_epub.set_cover("title.jpg", open("title.jpg", "rb").read(), create_page=False)
cover_page = epub.EpubCoverHtml(image_name="title.jpg")
cover_page.add_item(site_css)

final_epub.add_item(cover_page)
final_epub.spine.append(cover_page)

# create nav page
nav = epub.EpubNav(title="17776")
nav.add_item(site_css)
final_epub.add_item(epub.EpubNcx())
final_epub.add_item(nav)
final_epub.spine.append(nav)

print("copying text... ", end="")
for path_title in PATH_TITLE_MAP:
    chapter_path = path_title[0]
    chapter_title = path_title[1]
    chapter_epub = epub.EpubHtml(title=chapter_title, file_name=f"{chapter_path}.xhtml")

    with open(f"html/{chapter_path}.html") as html:
        soup = BeautifulSoup(html, "html.parser")
        section = soup.find("section")
        chapter_html = ""
        
        for item in section.children:
            if item == "\n":
                continue

            if item.name == "p":
                chapter_html += str(item) + "\n"
            elif item.name == "div" and ("image-container" in item["class"] or "image" in item["class"]):
                img_tag = item.contents[1]
                img_src = ""
                try:
                    img_src = img_tag["data-original"]
                except KeyError:
                    img_src = img_tag["src"]
                filename = img_src.split("/")[-1]
                chapter_html += f"<img src='images/{chapter_path}/{filename}'>" + "\n"
            elif item.name == "div" and "m-video" in item["class"]:
                # TODO: write transcript of video
                iframe = item.contents[1].contents[1].contents[1]
                yturl = f"https://youtube.com/watch?v={iframe["src"].split("/")[-1]}"
                chapter_html += f"<a href='{yturl}'>Youtube Video</a>" + "\n"

        chapter_epub.set_content(chapter_html.encode("utf-8"))

    chapter_epub.add_item(style_css)
    chapter_epub.add_item(site_css)

    final_epub.add_item(chapter_epub)
    final_epub.spine.append(chapter_epub)
    final_epub.toc.append(epub.Link(f"{chapter_path}.xhtml", chapter_title, f"{chapter_path}"))
print("done")

print("leaving temp directory")
os.chdir("..")

print("writing epub... ", end="")
epub.write_epub("17776.epub", final_epub, {})
print("done")