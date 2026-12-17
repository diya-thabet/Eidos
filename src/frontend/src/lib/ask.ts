/** A yes or no question in a dialog of our own. Built by hand, so that any part of the app can ask. */
export function ask(question: string, yes: string): Promise<boolean> {
  return new Promise((resolve) => {
    const asker = document.activeElement;
    const dialog = document.createElement("dialog");
    dialog.className =
      "m-auto w-full max-w-sm rounded-xl border border-line bg-surface p-6 text-ink shadow-2xl backdrop:bg-black/50 backdrop:backdrop-blur-sm";
    const words = document.createElement("p");
    words.id = "ask-words";
    words.className = "break-words";
    words.textContent = question;
    dialog.setAttribute("aria-labelledby", words.id);

    const answer = (value: boolean) => {
      dialog.remove();
      // removing a dialog leaves the focus on the page: give it back to what asked
      if (asker instanceof HTMLElement) asker.focus();
      resolve(value);
    };
    const button = (text: string, look: string, value: boolean) => {
      const made = document.createElement("button");
      made.type = "button";
      made.textContent = text;
      made.className = `rounded-lg px-4 py-2 font-semibold focus-visible:outline-2 focus-visible:outline-accent ${look}`;
      made.addEventListener("click", () => answer(value));
      return made;
    };
    const row = document.createElement("div");
    row.className = "mt-5 flex justify-end gap-2";
    // the safe answer first, so that it is the one focused
    row.append(button("Cancel", "border border-ink/50", false), button(yes, "bg-red-700 text-white", true));
    dialog.append(words, row);
    dialog.addEventListener("cancel", () => answer(false));
    document.body.append(dialog);
    // test browsers have no modal dialogs
    if (dialog.showModal) dialog.showModal();
    else dialog.setAttribute("open", "");
  });
}
