"use strict";

const STATUS = ["Pendente", "Em andamento", "Concluído"];
const CLASSE_STATUS = {
  "Pendente": "status-pendente",
  "Em andamento": "status-andamento",
  "Concluído": "status-concluido",
};
const CLASSE_PRIORIDADE = {
  "Baixa": "prioridade-baixa",
  "Média": "prioridade-media",
  "Alta": "prioridade-alta",
};

let tarefas = [];
let arquivadas = [];
let categorias = [];
let filtro = "Todas";
let busca = "";
let filtroCategoria = "";
let filtroPrioridade = "";
let visao = "";
let idsVisao = null;
let editandoId = null;
const ROTULOS_LEMBRETE = {
  0: "Lembrete no prazo",
  60: "Lembrete 1 hora antes",
  1440: "Lembrete 1 dia antes",
};

/* Token de acesso (uso pela rede local): fica guardado no navegador e
   vai no cabeçalho de todas as chamadas. Sem token configurado no
   servidor, nada disso aparece e o uso local continua igual. */
const CHAVE_TOKEN = "taskmanager-token";

function tokenGuardado() {
  try { return localStorage.getItem(CHAVE_TOKEN); } catch (_) { return null; }
}

function guardarToken(token) {
  try {
    if (token) localStorage.setItem(CHAVE_TOKEN, token);
    else localStorage.removeItem(CHAVE_TOKEN);
  } catch (_) { /* navegador sem localStorage: segue sem guardar */ }
  atualizarBotaoSair();
}

function atualizarBotaoSair() {
  document.getElementById("botao-sair")
    .classList.toggle("oculto", !tokenGuardado());
}

function mostrarEntrada(mensagemErro = "") {
  document.getElementById("entrada").classList.remove("oculto");
  document.getElementById("conteudo").classList.add("oculto");
  const erroEl = document.getElementById("entrada-erro");
  erroEl.textContent = mensagemErro;
  erroEl.classList.toggle("oculto", !mensagemErro);
  document.getElementById("token").focus();
}

function esconderEntrada() {
  document.getElementById("entrada").classList.add("oculto");
  document.getElementById("conteudo").classList.remove("oculto");
}

const listaEl = document.getElementById("lista");
const vazioEl = document.getElementById("vazio");
const mensagemEl = document.getElementById("mensagem");
const formularioEl = document.getElementById("formulario");
const painelEl = document.getElementById("painel-formulario");
const botaoNovaTarefaEl = document.getElementById("botao-nova-tarefa");
const formularioTituloEl = document.getElementById("formulario-titulo");
const botaoSalvarEl = document.getElementById("botao-salvar");
const botaoCancelarEl = document.getElementById("botao-cancelar");
const categoriaEl = document.getElementById("categoria");
const filtroCategoriaEl = document.getElementById("filtro-categoria");

async function api(caminho, opcoes = {}) {
  const cabecalhos = { "Content-Type": "application/json" };
  const token = tokenGuardado();
  if (token) cabecalhos["Authorization"] = `Bearer ${token}`;
  const resposta = await fetch(caminho, { ...opcoes, headers: cabecalhos });
  if (resposta.status === 401) {
    // Token ausente ou errado: volta para a tela de entrada.
    mostrarEntrada(token ? "Token inválido. Confira e tente de novo." : "");
    throw new Error("Acesso protegido por token.");
  }
  if (!resposta.ok) {
    let detalhe = "Algo deu errado. Tente de novo.";
    try {
      const dados = await resposta.json();
      if (typeof dados.detail === "string") detalhe = dados.detail;
    } catch (_) { /* resposta sem JSON */ }
    throw new Error(detalhe);
  }
  return resposta.json();
}

function mostrarMensagem(texto, erro = false) {
  mensagemEl.textContent = texto;
  mensagemEl.classList.toggle("erro", erro);
  mensagemEl.classList.remove("oculto");
  clearTimeout(mostrarMensagem.temporizador);
  mostrarMensagem.temporizador = setTimeout(
    () => mensagemEl.classList.add("oculto"), 4000
  );
}

/* Painel do formulário: no celular ele abre/fecha pelo botão
   "+ Nova tarefa"; no computador o CSS mantém o painel sempre visível. */
function definirPainelAberto(aberto) {
  painelEl.classList.toggle("aberto", aberto);
  botaoNovaTarefaEl.setAttribute("aria-expanded", String(aberto));
  botaoNovaTarefaEl.textContent = aberto ? "Fechar formulário" : "+ Nova tarefa";
}

botaoNovaTarefaEl.addEventListener("click", () => {
  definirPainelAberto(!painelEl.classList.contains("aberto"));
});

function atualizarContadores() {
  document.getElementById("total-todas").textContent = tarefas.length;
  document.getElementById("total-pendente").textContent =
    tarefas.filter((t) => t.status === "Pendente").length;
  document.getElementById("total-andamento").textContent =
    tarefas.filter((t) => t.status === "Em andamento").length;
  document.getElementById("total-concluido").textContent =
    tarefas.filter((t) => t.status === "Concluído").length;
  document.getElementById("total-arquivadas").textContent = arquivadas.length;
}

function tarefasVisiveis() {
  const termo = busca.trim().toLowerCase();
  const fonte = filtro === "Arquivadas" ? arquivadas : tarefas;
  return fonte.filter((tarefa) => {
    if (visao && idsVisao && !idsVisao.has(tarefa.id)) return false;
    if (filtro !== "Todas" && filtro !== "Arquivadas"
        && tarefa.status !== filtro) return false;
    if (filtroCategoria && tarefa.categoria !== filtroCategoria) return false;
    if (filtroPrioridade && tarefa.prioridade !== filtroPrioridade) return false;
    if (!termo) return true;
    return [tarefa.titulo, tarefa.descricao, tarefa.responsavel]
      .some((campo) => campo.toLowerCase().includes(termo));
  });
}

function elemento(tag, classe, texto) {
  const el = document.createElement(tag);
  if (classe) el.className = classe;
  if (texto !== undefined) el.textContent = texto;
  return el;
}

function formatarDataHora(iso) {
  const data = new Date(iso);
  return data.toLocaleString("pt-BR", {
    day: "2-digit", month: "2-digit", year: "numeric",
    hour: "2-digit", minute: "2-digit",
  });
}

function estaVencida(tarefa) {
  return tarefa.prazo && tarefa.status !== "Concluído"
    && new Date(tarefa.prazo) < new Date();
}

function criarCartao(tarefa) {
  const vencida = estaVencida(tarefa);
  const cartao = elemento(
    "article",
    `cartao ${CLASSE_STATUS[tarefa.status]}${vencida ? " vencida" : ""}`
  );

  const topo = elemento("div", "cartao-topo");
  topo.append(
    elemento("h3", "cartao-titulo", tarefa.titulo),
    elemento("span", "cartao-id", `#${tarefa.id}`)
  );

  const meta = elemento("div", "cartao-meta");
  meta.append(
    elemento("span", `selo ${CLASSE_PRIORIDADE[tarefa.prioridade]}`, tarefa.prioridade),
    elemento("span", "selo selo-categoria", tarefa.categoria)
  );
  if (tarefa.prazo) {
    meta.append(elemento(
      "span",
      vencida ? "prazo vencido" : "prazo",
      `${vencida ? "Vencida" : "Prazo"} · ${formatarDataHora(tarefa.prazo)}`
    ));
  }
  if (tarefa.lembrete_minutos_antes !== null
      && tarefa.lembrete_minutos_antes !== undefined) {
    meta.append(elemento(
      "span", "selo selo-lembrete",
      ROTULOS_LEMBRETE[tarefa.lembrete_minutos_antes]
    ));
  }
  if (tarefa.status === "Concluído" && tarefa.concluida_em) {
    meta.append(elemento(
      "span", "prazo", `Concluída em ${formatarDataHora(tarefa.concluida_em)}`
    ));
  }

  const responsavel = elemento("p", "cartao-responsavel");
  responsavel.append(
    elemento("span", null, "Responsável: "),
    document.createTextNode(tarefa.responsavel)
  );

  const acoes = elemento("div", "cartao-acoes");

  const seletor = elemento("select");
  seletor.setAttribute("aria-label", `Status da tarefa ${tarefa.id}`);
  for (const status of STATUS) {
    const opcao = elemento("option", null, status);
    opcao.value = status;
    opcao.selected = status === tarefa.status;
    seletor.append(opcao);
  }
  seletor.addEventListener("change", () => alterarStatus(tarefa, seletor.value));

  const botaoEditar = elemento("button", "botao", "Editar");
  botaoEditar.type = "button";
  botaoEditar.addEventListener("click", () => iniciarEdicao(tarefa));

  const botaoExcluir = elemento("button", "botao perigo", "Excluir");
  botaoExcluir.type = "button";
  botaoExcluir.addEventListener("click", () => excluirTarefa(tarefa));

  acoes.append(seletor, botaoEditar, botaoExcluir);

  // Adiar empurra prazo e lembrete juntos (amanhã ou semana que vem).
  if (tarefa.prazo && tarefa.status !== "Concluído" && !tarefa.arquivada) {
    const botaoAmanha = elemento("button", "botao", "Adiar p/ amanhã");
    botaoAmanha.type = "button";
    botaoAmanha.addEventListener("click", () => adiarTarefa(tarefa, 1));
    const botaoSemana = elemento("button", "botao", "Adiar 1 semana");
    botaoSemana.type = "button";
    botaoSemana.addEventListener("click", () => adiarTarefa(tarefa, 7));
    acoes.append(botaoAmanha, botaoSemana);
  }

  // Arquivar só faz sentido em concluída; na aba Arquivadas, desarquivar.
  if (tarefa.arquivada) {
    const botaoDesarquivar = elemento("button", "botao", "Desarquivar");
    botaoDesarquivar.type = "button";
    botaoDesarquivar.addEventListener(
      "click", () => alternarArquivada(tarefa, false)
    );
    acoes.append(botaoDesarquivar);
  } else if (tarefa.status === "Concluído") {
    const botaoArquivar = elemento("button", "botao", "Arquivar");
    botaoArquivar.type = "button";
    botaoArquivar.addEventListener(
      "click", () => alternarArquivada(tarefa, true)
    );
    acoes.append(botaoArquivar);
  }
  cartao.append(
    topo,
    elemento("p", "cartao-descricao", tarefa.descricao),
    meta,
    responsavel,
    acoes
  );
  return cartao;
}

function renderizar() {
  atualizarContadores();
  const visiveis = tarefasVisiveis();
  listaEl.replaceChildren(...visiveis.map(criarCartao));
  vazioEl.classList.toggle("oculto", visiveis.length > 0);
  if (visiveis.length === 0) {
    if (filtro === "Arquivadas" && arquivadas.length === 0) {
      vazioEl.textContent = "Nenhuma tarefa arquivada.";
    } else {
      vazioEl.textContent = tarefas.length === 0
        ? "Nenhuma tarefa cadastrada."
        : "Nenhuma tarefa encontrada com esse filtro ou busca.";
    }
  }
}

function renderizarCategorias() {
  const selecionada = categoriaEl.value;
  categoriaEl.replaceChildren(...categorias.map((nome) => {
    const opcao = elemento("option", null, nome);
    opcao.value = nome;
    return opcao;
  }));
  if (categorias.includes(selecionada)) categoriaEl.value = selecionada;
  else if (categorias.includes("Pessoal")) categoriaEl.value = "Pessoal";

  const filtroAtual = filtroCategoriaEl.value;
  const todas = elemento("option", null, "Todas as categorias");
  todas.value = "";
  filtroCategoriaEl.replaceChildren(todas, ...categorias.map((nome) => {
    const opcao = elemento("option", null, nome);
    opcao.value = nome;
    return opcao;
  }));
  filtroCategoriaEl.value = categorias.includes(filtroAtual) ? filtroAtual : "";
  filtroCategoria = filtroCategoriaEl.value;

  document.getElementById("categorias-lista").replaceChildren(
    ...categorias.map((nome) => {
      const chip = elemento("span", "categoria-chip");
      chip.append(document.createTextNode(nome));
      const renomear = elemento("button", null, "renomear");
      renomear.type = "button";
      renomear.setAttribute("aria-label", `Renomear categoria ${nome}`);
      renomear.addEventListener("click", () => renomearCategoria(nome));
      const excluir = elemento("button", null, "excluir");
      excluir.type = "button";
      excluir.setAttribute("aria-label", `Excluir categoria ${nome}`);
      excluir.addEventListener("click", () => excluirCategoria(nome));
      chip.append(renomear, excluir);
      return chip;
    })
  );
}

async function carregarCategorias() {
  const dados = await api("/categorias");
  categorias = dados.map((categoria) => categoria.nome);
  renderizarCategorias();
}

async function carregarTarefas() {
  // Ativas e arquivadas vêm separadas: arquivada não entra na lista
  // principal nem nos contadores de status. A visão (Hoje/Semana) usa a
  // mesma consulta do bot: a API devolve quem entra, a tela só filtra.
  const pedidos = [api("/tarefas"), api("/tarefas?arquivadas=true")];
  if (visao) pedidos.push(api(`/tarefas?visao=${visao}`));
  const [ativas, arquivadasDados, daVisao] = await Promise.all(pedidos);
  tarefas = ativas;
  arquivadas = arquivadasDados;
  idsVisao = visao ? new Set(daVisao.map((tarefa) => tarefa.id)) : null;
  renderizar();
}

async function adiarTarefa(tarefa, dias) {
  try {
    const atualizada = await api(`/tarefas/${tarefa.id}/adiar`, {
      method: "POST", body: JSON.stringify({ dias }),
    });
    mostrarMensagem(
      `Tarefa #${tarefa.id} adiada para ${formatarDataHora(atualizada.prazo)}.`
    );
    await carregarTarefas();
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
}

async function renomearCategoria(nome) {
  const novo = prompt(`Novo nome para a categoria "${nome}":`, nome);
  if (!novo || novo.trim() === nome) return;
  try {
    await api(`/categorias/${encodeURIComponent(nome)}`, {
      method: "PUT", body: JSON.stringify({ nome: novo.trim() }),
    });
    mostrarMensagem(`Categoria renomeada para "${novo.trim()}".`);
    await carregarCategorias();
    await carregarTarefas();
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
}

async function excluirCategoria(nome) {
  if (!confirm(`Excluir a categoria "${nome}"? Só é possível se ela estiver vazia.`)) return;
  try {
    await api(`/categorias/${encodeURIComponent(nome)}`, { method: "DELETE" });
    mostrarMensagem(`Categoria "${nome}" excluída.`);
    await carregarCategorias();
    await carregarTarefas();
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
}

async function alternarArquivada(tarefa, arquivar) {
  try {
    await api(`/tarefas/${tarefa.id}/${arquivar ? "arquivar" : "desarquivar"}`, {
      method: "POST",
    });
    mostrarMensagem(
      `Tarefa #${tarefa.id} ${arquivar ? "arquivada" : "desarquivada"}.`
    );
    await carregarTarefas();
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
}

async function carregarTudo() {
  try {
    await carregarCategorias();
    await carregarTarefas();
  } catch (erro) {
    if (erro.message !== "Acesso protegido por token.") {
      mostrarMensagem(erro.message, true);
    }
  }
}

async function alterarStatus(tarefa, status) {
  try {
    await api(`/tarefas/${tarefa.id}`, {
      method: "PUT",
      body: JSON.stringify({ status }),
    });
    mostrarMensagem(`Tarefa #${tarefa.id} agora está "${status}".`);
    await carregarTarefas();
  } catch (erro) {
    mostrarMensagem(erro.message, true);
    renderizar();
  }
}

function iniciarEdicao(tarefa) {
  editandoId = tarefa.id;
  document.getElementById("titulo").value = tarefa.titulo;
  document.getElementById("descricao").value = tarefa.descricao;
  document.getElementById("responsavel").value = tarefa.responsavel;
  const soData = Boolean(tarefa.prazo && tarefa.prazo.endsWith("T23:59:00"));
  document.getElementById("prazo-so-data").checked = soData;
  aplicarTipoPrazo();
  document.getElementById("prazo").value = tarefa.prazo
    ? (soData ? tarefa.prazo.slice(0, 10) : tarefa.prazo.slice(0, 16)) : "";
  document.getElementById("lembrete").value =
    tarefa.lembrete_minutos_antes === null
      || tarefa.lembrete_minutos_antes === undefined
      ? "" : String(tarefa.lembrete_minutos_antes);
  document.getElementById("prioridade").value = tarefa.prioridade;
  categoriaEl.value = tarefa.categoria;
  formularioTituloEl.textContent = `Editando tarefa #${tarefa.id}`;
  botaoSalvarEl.textContent = "Salvar alterações";
  botaoCancelarEl.classList.remove("oculto");
  definirPainelAberto(true);
  painelEl.scrollIntoView({ behavior: "smooth", block: "start" });
  document.getElementById("titulo").focus();
}

function aplicarTipoPrazo() {
  const campo = document.getElementById("prazo");
  const soData = document.getElementById("prazo-so-data").checked;
  const valor = campo.value;
  campo.type = soData ? "date" : "datetime-local";
  // Mantém a data já escolhida ao trocar o tipo do campo.
  campo.value = soData ? valor.slice(0, 10)
    : (valor.length === 10 ? `${valor}T09:00` : valor);
}

document.getElementById("prazo-so-data")
  .addEventListener("change", aplicarTipoPrazo);

function cancelarEdicao() {
  editandoId = null;
  formularioEl.reset();
  aplicarTipoPrazo();
  document.getElementById("prioridade").value = "Média";
  if (categorias.includes("Pessoal")) categoriaEl.value = "Pessoal";
  formularioTituloEl.textContent = "Nova tarefa";
  botaoSalvarEl.textContent = "Cadastrar tarefa";
  botaoCancelarEl.classList.add("oculto");
  definirPainelAberto(false);
}

async function excluirTarefa(tarefa) {
  if (!confirm(`Excluir a tarefa #${tarefa.id} "${tarefa.titulo}"?`)) return;
  try {
    await api(`/tarefas/${tarefa.id}`, { method: "DELETE" });
    if (editandoId === tarefa.id) cancelarEdicao();
    mostrarMensagem(`Tarefa #${tarefa.id} excluída.`);
    await carregarTarefas();
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
}

formularioEl.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const prazo = document.getElementById("prazo").value;
  const dados = {
    titulo: document.getElementById("titulo").value.trim(),
    descricao: document.getElementById("descricao").value.trim(),
    responsavel: document.getElementById("responsavel").value.trim(),
    prazo: prazo || null,
    prioridade: document.getElementById("prioridade").value,
    categoria: categoriaEl.value,
    lembrete_minutos_antes: document.getElementById("lembrete").value === ""
      ? null : Number(document.getElementById("lembrete").value),
  };
  if (dados.lembrete_minutos_antes !== null && !dados.prazo) {
    mostrarMensagem("Lembrete só com prazo: defina o prazo da tarefa.", true);
    return;
  }
  try {
    if (editandoId === null) {
      await api("/tarefas", { method: "POST", body: JSON.stringify(dados) });
      mostrarMensagem("Tarefa cadastrada.");
    } else {
      await api(`/tarefas/${editandoId}`, {
        method: "PUT", body: JSON.stringify(dados),
      });
      mostrarMensagem(`Tarefa #${editandoId} atualizada.`);
    }
    cancelarEdicao();
    await carregarTarefas();
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
});

botaoCancelarEl.addEventListener("click", cancelarEdicao);

async function adicionarCategoria() {
  const campo = document.getElementById("nova-categoria");
  const nome = campo.value.trim();
  if (!nome) return;
  try {
    const criada = await api("/categorias", {
      method: "POST", body: JSON.stringify({ nome }),
    });
    campo.value = "";
    await carregarCategorias();
    categoriaEl.value = criada.nome;
    mostrarMensagem(`Categoria "${criada.nome}" adicionada.`);
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
}

document.getElementById("botao-adicionar-categoria")
  .addEventListener("click", adicionarCategoria);
document.getElementById("nova-categoria").addEventListener("keydown", (evento) => {
  if (evento.key === "Enter") {
    evento.preventDefault();
    adicionarCategoria();
  }
});

document.querySelectorAll(".contador").forEach((botao) => {
  botao.addEventListener("click", () => {
    filtro = botao.dataset.filtro;
    document.querySelectorAll(".contador").forEach((outro) =>
      outro.classList.toggle("ativo", outro === botao)
    );
    renderizar();
  });
});

document.querySelectorAll(".visao").forEach((botao) => {
  botao.addEventListener("click", async () => {
    visao = botao.dataset.visao;
    document.querySelectorAll(".visao").forEach((outro) =>
      outro.classList.toggle("ativo", outro === botao)
    );
    try {
      await carregarTarefas();
    } catch (erro) {
      if (erro.message !== "Acesso protegido por token.") {
        mostrarMensagem(erro.message, true);
      }
    }
  });
});

document.getElementById("busca").addEventListener("input", (evento) => {
  busca = evento.target.value;
  renderizar();
});

filtroCategoriaEl.addEventListener("change", (evento) => {
  filtroCategoria = evento.target.value;
  renderizar();
});

document.getElementById("filtro-prioridade").addEventListener("change", (evento) => {
  filtroPrioridade = evento.target.value;
  renderizar();
});

document.getElementById("formulario-entrada")
  .addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const campo = document.getElementById("token");
    guardarToken(campo.value.trim());
    try {
      await carregarCategorias();
      await carregarTarefas();
      campo.value = "";
      esconderEntrada();
    } catch (erro) {
      // api() já reabriu a entrada com a mensagem; token errado não fica.
      guardarToken(null);
    }
  });

document.getElementById("botao-sair").addEventListener("click", () => {
  guardarToken(null);
  tarefas = [];
  arquivadas = [];
  idsVisao = null;
  renderizar();
  mostrarEntrada();
});

atualizarBotaoSair();
carregarTudo();
