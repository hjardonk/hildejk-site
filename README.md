# hildejk.xyz

Plain HTML, nothing to install. Whatever is in this repository is what the website shows; the one exception is the CV PDF, which GitHub rebuilds from `cv/hjk_cv.tex` each time the site is published.

## How to edit

1. Open the page's file on github.com (see the table below) and click the pencil icon.
2. Change the text. Every page has a `Page content starts here` comment; only edit below it.
3. Click **Commit changes**. The site updates about a minute later.

| Page          | File                        |
|---------------|-----------------------------|
| Home          | `index.html`                |
| Research      | `research/index.html`       |
| Publications  | `publications/index.html`   |
| Teaching      | `teaching/index.html`       |
| Mentoring     | `mentoring/index.html`      |
| CV            | `cv/index.html`             |
| CV (PDF)      | `cv/hjk_cv.tex`             |
| Contact       | `contact/index.html`        |
| Colors, fonts | `style.css`                 |

## Publications update themselves (almost)

On the 1st of every month, GitHub compares the publications page with [OpenAlex](https://openalex.org) (a free publication database that finds you through your ORCID). If it finds a new paper, a preprint that has since been published, or a free PDF for a paper that has none, it opens a **pull request** and GitHub emails you. Then:

1. Open the pull request and look at **Files changed**.
2. If it looks right, click **Merge pull request**. The site updates a minute later.
3. If not, fix the text in that pull request, or close it.

Nothing is published until you merge. If nothing changed, you hear nothing. To run the check right away: **Actions** tab → **Check publications** → **Run workflow**.

- **A paper that should never be listed** (an erratum, a duplicate): add its ID, shown in the pull request, to `.github/scripts/publications-ignore.txt`.
- **GitHub pauses monthly jobs after 60 days with no commits.** It emails you first. If that happens, go to **Actions** → **Check publications** → **Enable workflow**. Any commit, including merging one of these pull requests, also keeps it running.
- **PDF links** go to arXiv first, otherwise to a repository copy. A link is only added if it really downloads a PDF (publisher sites that show logins or bot checks are skipped). To keep a paper without one, delete its link and put `<!-- no pdf -->` inside its `<li>`.
- The script is `.github/scripts/update_publications.py`. It only adds papers, moves preprints and adds PDF links; it never deletes anything else.

## Papers on the Research page

Each theme on the Research page has a collapsed "Papers on this topic" list. The monthly check refills these lists, and any change appears in its pull request. Don't edit a list by hand, because it gets rewritten. Change `.github/scripts/research-topics.txt` instead:

- **Change what counts as a theme:** edit its `keywords`.
- **Fix one paper:** add its DOI or part of its title under `always` or `never`.
- **Keep a paper off the Research page entirely:** add it under `[no theme]` at the bottom of that file. Not every paper needs a theme.
- **Add a theme:** add a section to that file, then copy the two `<!-- papers:... -->` lines into `research/index.html` with the new section's name.

A paper that matches no keywords is placed under a theme only if it is clearly similar to papers already there (shared words and references). The pull request marks those as a best guess. Otherwise the paper stays off the Research page but remains on the Publications page.

## Findability (search engines and AI)

These files help Google, Scholar-like tools and AI assistants find and describe you correctly. They rarely need changes.

- `sitemap.xml`: the list of pages. Add a line if you create a new page.
- `robots.txt`: allows all crawlers and points to the sitemap.
- `llms.txt`: a plain-text summary of you and your research for AI tools. Update it if your position or research themes change.
- In `index.html`, the `application/ld+json` block describes you (name, position, ORCID, topics) in a format search engines read.
- Each page's `og:` tags control the preview card when someone shares a link. The `description` line on each page is also what Google shows under the link.

Optional: add the site to [Google Search Console](https://search.google.com/search-console) to see which searches bring people here, and submit `https://hildejk.xyz/sitemap.xml` there.

## Common tasks

**Add a paper by hand.** In `publications/index.html`, copy an existing `<li> … </li>` block, paste it at the top of the right section, and change the details. There is a ready-to-copy example in a comment at the top of the list.

**Add a student.** In `mentoring/index.html`, copy one `<li> … </li>` line and edit it. The CV PDF picks it up automatically. In the grey note, `with Ming Cao` lists co-supervisors and `main supervisor: …` means you were not the main supervisor; the CV turns these into initials and the † mark. For PhD students, add `graduated …` inside the brackets once they defend.

**Update the CV.** The CV PDF is rebuilt every time the site is published. Its papers, students and Groningen courses come from the Publications, Mentoring and Teaching pages, so edit those pages, never those lists in the `.tex` file. Everything else (positions, talks, grants, committees, ...) you edit in `cv/hjk_cv.tex` on github.com. Footnotes for individual papers go in `cv/publication-notes.txt`. In LaTeX, write `&`, `%` and `_` as `\&`, `\%` and `\_`. If the LaTeX fails to compile, the site still publishes, with the previous `cv/hjk_cv.pdf`, and the **Publish site** run in the **Actions** tab shows a warning.

The CV web page (`cv/index.html`) is a short summary written by hand: when you add a position, grant or service role to the PDF, add it there too if it belongs in the summary.

**Replace the photo.** Upload a new `img/HJK_photo.jpg`. Keep it small, around 600 px tall.

**Add a link to the menu.** The menu is copied in every page (8 HTML files, including `404.html`). Use github.com's search, or any editor's "find in files", to update all of them.

## HTML cheat sheet

| You want            | Write                                        |
|---------------------|----------------------------------------------|
| A paragraph         | `<p>Text</p>`                                |
| Bold / italic       | `<b>bold</b>`, `<i>italic</i>`               |
| A link              | `<a href="https://example.com">text</a>`     |
| A list item         | `<li>Item</li>` (inside `<ul> … </ul>`)      |
| A heading           | `<h2>Heading</h2>`                           |
| Grey small text     | `<span class="note">text</span>`             |

## Other files

- `CNAME`: tells GitHub Pages the domain is hildejk.xyz. Don't delete it.
- `.github/workflows/deploy.yml`: publishes the files on every commit to `main`. You never need to touch it.
- `.github/workflows/update-publications.yml`: the monthly publication check described above.
- `favicon.svg`, `favicon-32.png`, `apple-touch-icon.png`: the browser-tab icon (a canard cycle with head on a cubic critical manifold). The PNGs are for Safari and iPhone home screens.

## Visitor statistics

Visits are counted by [GoatCounter](https://hildejk.goatcounter.com): free, no cookies, so no consent banner is needed. Every page ends with one `<script data-goatcounter=…>` line; copy it into any new page you add. Clicks on the CV PDF are counted too, as "CV download", through the `data-goatcounter-click` attribute on those links. Your own visits are counted unless you turn that off in GoatCounter's settings.
