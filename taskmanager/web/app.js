"use strict";

const STATUS = ["Pendente", "Em andamento", "Concluído"];
const CLASSE_STATUS = {
  "Pendente": "status-pendente",
  "Em andamento": "status-andamento",
  "Concluído": "status-concluido",
};

let tarefas = [];
let filtro = "Todas";
let busca = "";
let editandoId = null;

const listaEl = document.getElementById("lista");
const vazioEl = document.getElementById("vazio");
const mensagemEl = document.getElementById("mensagem");
const formularioEl = document.getElementById("formulario");
const formularioTituloEl = document.getElementById("formulario-titulo");
const botaoSalvarEl = document.getElementById("botao-salvar");
const botaoCancelarEl = document.getElementById("botao-cancelar");

async function api(caminho, opcoes = {}) {
  const resposta = await fetch(caminho, {
    headers: { "Content-Type": "application/json" },
    ...opcoes,
  });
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

function atualizarContadores() {
  document.getElementById("total-todas").textContent = tarefas.length;
  document.getElementById("total-pendente").textContent =
    tarefas.filter((t) => t.status === "Pendente").length;
  document.getElementById("total-andamento").textContent =
    tarefas.filter((t) => t.status === "Em andamento").length;
  document.getElementById("total-concluido").textContent =
    tarefas.filter((t) => t.status === "Concluído").length;
}

function tarefasVisiveis() {
  const termo = busca.trim().toLowerCase();
  return tarefas.filter((tarefa) => {
    if (filtro !== "Todas" && tarefa.status !== filtro) return false;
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

function criarCartao(tarefa) {
  const cartao = elemento("article", `cartao ${CLASSE_STATUS[tarefa.status]}`);

  const topo = elemento("div", "cartao-topo");
  topo.append(
    elemento("h3", "cartao-titulo", tarefa.titulo),
    elemento("span", "cartao-id", `#${tarefa.id}`)
  );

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
  cartao.append(topo, elemento("p", "cartao-descricao", tarefa.descricao), responsavel, acoes);
  return cartao;
}

function renderizar() {
  atualizarContadores();
  const visiveis = tarefasVisiveis();
  listaEl.replaceChildren(...visiveis.map(criarCartao));
  vazioEl.classList.toggle("oculto", visiveis.length > 0);
  if (visiveis.length === 0) {
    vazioEl.textContent = tarefas.length === 0
      ? "Nenhuma tarefa por aqui. Cadastre a primeira no formulário ao lado."
      : "Nenhuma tarefa encontrada com esse filtro ou busca.";
  }
}

async function carregarTarefas() {
  try {
    tarefas = await api("/tarefas");
    renderizar();
  } catch (erro) {
    mostrarMensagem(erro.message, true);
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
  formularioTituloEl.textContent = `Editando tarefa #${tarefa.id}`;
  botaoSalvarEl.textContent = "Salvar alterações";
  botaoCancelarEl.classList.remove("oculto");
  document.getElementById("titulo").focus();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

function cancelarEdicao() {
  editandoId = null;
  formularioEl.reset();
  formularioTituloEl.textContent = "Nova tarefa";
  botaoSalvarEl.textContent = "Cadastrar tarefa";
  botaoCancelarEl.classList.add("oculto");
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
  const dados = {
    titulo: document.getElementById("titulo").value.trim(),
    descricao: document.getElementById("descricao").value.trim(),
    responsavel: document.getElementById("responsavel").value.trim(),
  };
  try {
    if (editandoId === null) {
      await api("/tarefas", { method: "POST", body: JSON.stringify(dados) });
      mostrarMensagem("Tarefa cadastrada.");
    } else {
      await api(`/tarefas/${editandoId}`, { method: "PUT", body: JSON.stringify(dados) });
      mostrarMensagem(`Tarefa #${editandoId} atualizada.`);
    }
    cancelarEdicao();
    await carregarTarefas();
  } catch (erro) {
    mostrarMensagem(erro.message, true);
  }
});

botaoCancelarEl.addEventListener("click", cancelarEdicao);

document.querySelectorAll(".contador").forEach((botao) => {
  botao.addEventListener("click", () => {
    filtro = botao.dataset.filtro;
    document.querySelectorAll(".contador").forEach((outro) =>
      outro.classList.toggle("ativo", outro === botao)
    );
    renderizar();
  });
});

document.getElementById("busca").addEventListener("input", (evento) => {
  busca = evento.target.value;
  renderizar();
});

carregarTarefas();
