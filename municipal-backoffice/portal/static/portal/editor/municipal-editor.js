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

    function imagePicker(quill, textarea) {
        if (!location.pathname.startsWith("/admin/")) {
            insertMedia(quill, "image");
            return;
        }
        const range = quill.getSelection(true);
        const municipality = textarea.form?.querySelector('[name="municipality"]')?.value || "";
        const dialog = document.createElement("dialog");
        dialog.className = "municipal-media-dialog";
        dialog.innerHTML = '<div class="municipal-media-head"><h2>Insérer une image</h2><button type="button" class="municipal-media-close" aria-label="Fermer">×</button></div>' +
            '<p>Ajoutez une image JPEG, PNG ou WebP (5 Mo maximum), choisissez une image existante ou indiquez son adresse HTTPS.</p>' +
            '<div class="municipal-media-actions"><label>Ajouter depuis mon ordinateur <input type="file" accept="image/jpeg,image/png,image/webp"></label></div>' +
            '<div class="municipal-media-remote"><input type="url" placeholder="https://exemple.sn/image.jpg" aria-label="Adresse de l’image"><button type="button">Insérer le lien</button></div>' +
            '<div class="municipal-media-status" role="status" aria-live="polite"></div><h3>Médiathèque de la commune</h3><div class="municipal-media-grid"></div>';
        document.body.append(dialog);
        const status = dialog.querySelector(".municipal-media-status");
        const grid = dialog.querySelector(".municipal-media-grid");
        function close() { dialog.close(); dialog.remove(); }
        dialog.querySelector(".municipal-media-close").addEventListener("click", close);
        dialog.addEventListener("close", () => dialog.remove(), {once: true});
        function choose(url, name) {
            const description = window.prompt("Description de l’image pour les lecteurs d’écran", name.replace(/\.[^.]+$/, ""));
            if (description === null) return;
            quill.insertEmbed(range.index, "image", url, "user");
            const picture = [...quill.root.querySelectorAll("img")].find(img => img.getAttribute("src") === url);
            if (picture) picture.alt = description.trim().slice(0, 200);
            quill.setSelection(range.index + 1, 0, "silent");
            close();
        }
        function showImages(images) {
            grid.replaceChildren();
            if (!images.length) { grid.textContent = "Aucune image pour cette commune."; return; }
            images.forEach(item => {
                const button = document.createElement("button");
                button.type = "button";
                button.className = "municipal-media-item";
                const preview = document.createElement("img");
                preview.src = item.url;
                preview.alt = "";
                preview.loading = "lazy";
                const caption = document.createElement("span");
                caption.textContent = item.name;
                button.append(preview, caption);
                button.addEventListener("click", () => choose(item.url, item.name));
                grid.append(button);
            });
        }
        async function load() {
            status.textContent = "Chargement des images…";
            try {
                const params = municipality ? "?municipality=" + encodeURIComponent(municipality) : "";
                const response = await fetch("/admin/medias/" + params, {credentials: "same-origin"});
                if (!response.ok) throw new Error("Médiathèque indisponible pour cette commune.");
                showImages((await response.json()).images);
                status.textContent = "";
            } catch (error) { status.textContent = error.message; }
        }
        dialog.querySelector('input[type="file"]').addEventListener("change", async event => {
            const file = event.target.files?.[0];
            if (!file) return;
            if (file.size > 5 * 1024 * 1024) { status.textContent = "L’image dépasse 5 Mo."; return; }
            const data = new FormData();
            data.append("image", file);
            if (municipality) data.append("municipality", municipality);
            const csrf = textarea.form?.querySelector('[name="csrfmiddlewaretoken"]')?.value;
            if (!csrf) { status.textContent = "Rechargez la page avant d’ajouter une image."; return; }
            status.textContent = "Envoi et vérification de l’image…";
            try {
                const response = await fetch("/admin/medias/ajouter/", {
                    method: "POST", body: data, headers: {"X-CSRFToken": csrf}, credentials: "same-origin"
                });
                const result = await response.json();
                if (!response.ok) throw new Error(result.error || "L’ajout a échoué.");
                choose(result.url, result.name);
            } catch (error) { status.textContent = error.message; }
        });
        dialog.querySelector(".municipal-media-remote button").addEventListener("click", () => {
            const value = httpsUrl(dialog.querySelector(".municipal-media-remote input").value)?.href;
            if (!value) { status.textContent = "Saisissez une adresse HTTPS valide."; return; }
            choose(value, "Image");
        });
        dialog.showModal();
        load();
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
            modules: {uploader: {handler() { imagePicker(this.quill, textarea); }}, toolbar: {
                container: [[{header: [2, 3, 4, false]}], ["bold", "italic", "underline", "strike"],
                    [{list: "ordered"}, {list: "bullet"}, "blockquote"], [{align: []}], ["link", "image", "video"], ["clean"]],
                handlers: {
                    image() { imagePicker(this.quill, textarea); },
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
