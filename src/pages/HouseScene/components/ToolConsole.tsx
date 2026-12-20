import { useEffect, useRef, useState } from 'react';

const commands = ['video', 'wallpapers', 'measure', 'sun'] as const;
export type Tool = typeof commands[number];

export function ToolConsole({ onSelect, onClose }: {
  onSelect: (tool: Tool | null) => void;
  onClose: () => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [command, setCommand] = useState('');
  const [invalid, setInvalid] = useState(false);

  useEffect(() => {
    const element = dialog.current!;
    element.showModal();
    element.querySelector('input')?.focus();
    return () => element.close();
  }, []);

  return (
    <dialog
      ref={dialog}
      aria-label="House tools"
      className="mx-auto mt-[15vh] w-[min(26rem,92vw)] rounded-xl bg-stone-900 p-4 text-stone-100 shadow-xl backdrop:bg-black/30"
      onCancel={onClose}
      onClick={event => {
        if (event.target === event.currentTarget) onClose();
      }}
      onKeyDown={event => {
        // Keep typing out of movement, interaction and scene shortcuts.
        event.stopPropagation();
        if (event.altKey && event.code === 'Backquote') {
          event.preventDefault();
          onClose();
        }
      }}
    >
      <form onSubmit={event => {
        event.preventDefault();
        const value = command.trim().toLowerCase();
        const tool = commands.find(name => name === value);
        if (tool) onSelect(tool);
        else if (value === 'hide') onSelect(null);
        else setInvalid(true);
      }}>
        <div className="mb-3 flex items-center justify-between">
          <label htmlFor="house-command" className="font-semibold">House tools</label>
          <button type="button" className="cursor-pointer text-sm text-stone-300" onClick={onClose}>Esc</button>
        </div>
        <input
          id="house-command" autoComplete="off" spellCheck={false}
          placeholder="Type a command and press Enter"
          className="w-full rounded-md border border-stone-600 bg-stone-800 px-3 py-2 font-mono text-sm outline-amber-200"
          value={command} aria-invalid={invalid}
          onChange={event => { setCommand(event.target.value); setInvalid(false); }}
        />
        {invalid && <p role="alert" className="mt-2 text-sm text-orange-200">Choose a command below.</p>}
        <div className="mt-3 flex flex-wrap gap-2">
          {[...commands, 'hide' as const].map(name => (
            <button type="button" key={name}
              className="cursor-pointer rounded-md bg-stone-700 px-2 py-1 font-mono text-sm hover:bg-stone-600"
              onClick={() => onSelect(name === 'hide' ? null : name)}>{name}</button>
          ))}
        </div>
      </form>
    </dialog>
  );
}
