"""Usage: python3 main.py <paper.pdf> [--decompose] [--feed] [--html]
default: --decompose --feed. --html (paused by default) also generates the explainer page."""
import sys, os
from extract import pdf_to_text

def main():
    pdf = sys.argv[1]
    flags = sys.argv[2:]
    do_dec = "--decompose" in flags or not [f for f in flags if f != "--html"]
    do_feed = "--feed" in flags or not [f for f in flags if f != "--html"]
    outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
    title = os.path.splitext(os.path.basename(pdf))[0]
    slug = "".join(c if c.isalnum() else "-" for c in title.lower())[:60].strip("-")
    print(f"extracting text from {pdf} ...")
    text = pdf_to_text(pdf)
    if do_dec:
        import decompose
        res = decompose.decompose(text)
        decompose.merge(outdir, res)
        slug = res["card"]["slug"]
        print(f"[decompose] card + facets merged: {slug}")
    if "--html" in flags:
        import pipeline1
        html = pipeline1.make_explainer_html(text, title)
        open(f"{outdir}/{slug}.explainer.html", "w").write(html)
        print(f"[html] {outdir}/{slug}.explainer.html")
    if do_feed:
        import pipeline2
        pipeline2.run(text, title, outdir, slug)
    print("viewer: python3 -m http.server 8787 → http://localhost:8787/viewer/facets.html")

if __name__ == "__main__":
    main()
