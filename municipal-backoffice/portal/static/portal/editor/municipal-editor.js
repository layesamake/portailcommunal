(() => {
    "use strict";
    const marker = "<!--municipal-rich-->";
    const labels = {
        bold: "Gras", italic: "Italique", underline: "Souligné", strike: "Barré",
        header: "Titre", list: "Liste", blockquote: "Citation", align: "Alignement",
        link: "Insérer un lien", image: "Insérer une image", video: "Insérer une vidéo",
        clean: "Effacer la mise en forme"
    };

    function httpsUrl(value) {
        try {
            const url = new URL(value);
            return url.protocol === "https:" && !url.username && !url.password ? url : null;
        } catch {
            return null;
        }
    }

    function videoUrl(value) {
        const url = httpsUrl(value);
        if (!url) return null;
        let id = null;
        if (url.hostname === "youtu.be") id = url.pathname.slice(1);
        if (["www.youtube.com", "youtube.com", "m.youtube.com"].includes(url.hostname)) {
            id = url.searchParams.get("v") || url.pathname.split("/").filter(Boolean).at(-1);
        }
        if (url.hostname === "www.youtube-nocookie.com") id = url.pathname.split("/").at(-1);
        if (id && /^[A-Za-z0-9_-]{11}$/.test(id)) return "https://www.youtube-nocookie.com/embed/" + id;
        if (["vimeo.com", "www.vimeo.com", "player.vimeo.com"].includes(url.hostname)) {
            const vimeoId = url.pathname.split("/").filter(Boolean).at(-1);
            if (/^[0-9]+$/.test(vimeoId)) return "https://player.vimeo.com/video/" + vimeoId;
        }
        return null;
    }

    function insertMedia(quill, kind) {
        const selection = quill.getSelection(true);
        const entered = window.prompt(kind === "image" ? "Adresse HTTPS de l’image" : "Lien HTTPS YouTube ou Vimeo");
        if (!entered) return;
        const value = kind === "image" ? httpsUrl(entered)?.href : videoUrl(entered);
        if (!value) {
            window.alert(kind === "image" ? "Saisissez une adresse HTTPS valide." : "Utilisez un lien YouTube ou Vimeo valide.");
            return;
        }
        quill.insertEmbed(selection.index, kind, value, "user");
        if (kind === "image") {
            const alt = window.prompt("Description de l’image pour les lecteurs d’écran (facultatif)") || "";
            if (alt) quill.formatText(selection.index, 1, "alt", alt, "user");
        }
        quill.setSelection(selection.index + 1, 0, "silent");
    }

    function mount(textarea) {
        if (textarea.dataset.municipalEditor || textarea.closest(".empty-form")) return;
        textarea.dataset.municipalEditor = "1";
        const wrapper = document.createElement("div");
        wrapper.className = "municipal-editor";
        const area = document.createElement("div");
        wrapper.append(area);
        textarea.insertAdjacentElement("afterend", wrapper);
        const quill = new Quill(area, {
            theme: "snow",
            placeholder: "Saisissez le contenu…",
            formats: ["header", "bold", "italic", "underline", "strike", "list", "blockquote", "align", "link", "image", "video", "alt"],
            modules: {uploader: {handler() { window.alert("Utilisez le bouton Image pour insérer une adresse HTTPS."); }}, toolbar: {
                container: [[{header: [2, 3, 4, false]}], ["bold", "italic", "underline", "strike"],
                    [{list: "ordered"}, {list: "bullet"}, "blockquote"], [{align: []}], ["link", "image", "video"], ["clean"]],
                handlers: {
                    image() { insertMedia(this.quill, "image"); },
                    video() { insertMedia(this.quill, "video"); }
                }
            }}
        });
        const accessibleLabel = textarea.labels?.[0]?.textContent?.trim() || "Éditeur de texte";
        quill.root.setAttribute("aria-label", accessibleLabel);
        quill.root.setAttribute("role", "textbox");
        quill.root.setAttribute("aria-multiline", "true");
        if (textarea.value.startsWith(marker)) {
            quill.clipboard.dangerouslyPasteHTML(textarea.value.slice(marker.length), "silent");
        } else {
            quill.setText(textarea.value, "silent");
        }
        wrapper.querySelectorAll(".ql-toolbar button, .ql-toolbar select").forEach(control => {
            const name = [...control.classList].find(item => item.startsWith("ql-"))?.slice(3);
            if (labels[name]) {
                const label = name === "list" ? (control.value === "ordered" ? "Liste numérotée" : "Liste à puces") : labels[name];
                control.setAttribute("aria-label", label);
                control.title = label;
            }
        });
        // Preserve the original text if the user only opens the form.
        let changed = false;
        function sync() {
            if (!changed) return;
            const html = quill.getSemanticHTML();
            textarea.value = quill.getLength() <= 1 ? "" : marker + html;
        }
        quill.on("text-change", () => { changed = true; sync(); });
        textarea.form?.addEventListener("submit", sync);
        // The original textarea is the form control submitted to Django.
        textarea.hidden = true;
        textarea.removeAttribute("required");
    }

    function initialize() {
        if (!window.Quill) return;
        const Video = Quill.import("formats/video");
        class EmbeddedVideo extends Video {
            html() { return this.domNode.outerHTML; }
        }
        Quill.register(EmbeddedVideo, true);
        document.querySelectorAll("textarea.municipal-rich-input").forEach(mount);
        document.addEventListener("formset:added", event => {
            event.target.querySelectorAll("textarea.municipal-rich-input").forEach(mount);
        });
    }
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initialize);
    else initialize();
})();
