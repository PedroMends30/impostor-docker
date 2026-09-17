import {
  createContext,
  useCallback,
  useContext,
  useRef,
  useState,
  type ReactNode,
} from "react";

type Tom = "neutro" | "erro" | "ok";
type Toast = { id: number; texto: string; tom: Tom };

const Ctx = createContext<(texto: string, tom?: Tom) => void>(() => {});

export function useToast() {
  return useContext(Ctx);
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const seq = useRef(0);

  const push = useCallback((texto: string, tom: Tom = "neutro") => {
    const id = ++seq.current;
    setToasts((t) => [...t, { id, texto, tom }]);
    window.setTimeout(() => {
      setToasts((t) => t.filter((x) => x.id !== id));
    }, 3800);
  }, []);

  return (
    <Ctx.Provider value={push}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className={`toast toast--${t.tom}`}>
            {t.texto}
          </div>
        ))}
      </div>
    </Ctx.Provider>
  );
}
