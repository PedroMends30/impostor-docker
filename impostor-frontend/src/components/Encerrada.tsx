type Props = { onSair: () => void };

export default function Encerrada({ onSair }: Props) {
  return (
    <section className="fase fase--centro">
      <div className="cartao cartao--aviso">
        <h2 className="titulo-secao">Sessão encerrada</h2>
        <p className="subtitulo">O host fechou a sala. Foi bom jogar.</p>
        <button className="botao botao--primario" onClick={onSair}>
          Voltar ao início
        </button>
      </div>
    </section>
  );
}
