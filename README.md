# Discover
Static editorial publication by Orchestrate Solutions, built by Python and deployed by GitHub Pages.

## Publish
Create a Markdown file under articles/ with JSON front matter (valid YAML subset). Required: title, slug, description, published (ISO date), category, status (draft or published). Optional: experiment_id and target_queries. The deliberately small Markdown renderer supports paragraphs, H2/H3, unordered lists and absolute HTTP(S) links. Drafts are never included in generated pages. Source in a public repository is public, even for drafts: never put private material here.

Run tests: python3 -m unittest discover -s tests -v
Build locally: python3 tools/build.py --base-url http://localhost:8080
Preview: python3 -m http.server 8080 --directory dist

Push reviewed content to main to deploy via GitHub Actions. The build emits article HTML, index, canonical links, JSON-LD, sitemap, RSS and robots.txt. Production canonical URL derives from Pages settings. No third-party tracker is installed yet. Register the publication in Search Console and configure hosted analytics before scoring experiments.

Custom domain: discover.orchestrate.solutions. In GitHub Pages settings set the domain; in Cloudflare add DNS-only CNAME discover -> orchestrate-solutions.github.io (not the apex custom domain). Enforce HTTPS after certificate provisioning. Do not change the apex record.
