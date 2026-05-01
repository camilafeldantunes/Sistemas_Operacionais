# ============================================================
# Trabalho Prático I - Sistemas Operacionais
# Simulador de Escalonamento de Processos
# ============================================================
# Aluno: [Seu Nome]
# Disciplina: Sistemas Operacionais
# ============================================================

# Importações necessárias
from collections import deque  # para usar fila no Round Robin


# ============================================================
# CLASSE: Processo
# Representa um processo com seus atributos de tempo
# ============================================================
class Processo:
    def __init__(self, pid, tempo_execucao, tempo_chegada=0):
        self.pid = pid                            # identificador do processo
        self.tempo_chegada = tempo_chegada        # quando o processo chegou (padrão: 0)
        self.tempo_execucao = tempo_execucao      # burst time original
        self.tempo_restante = tempo_execucao      # usado em SJF preemptivo e Round Robin
        self.tempo_inicio = -1                    # quando começou a executar pela primeira vez
        self.tempo_fim = -1                       # quando terminou de executar
        self.tempo_espera = 0                     # tempo total esperando na fila

    def resetar(self):
        """Reseta o processo para reuso em outra simulação"""
        self.tempo_restante = self.tempo_execucao
        self.tempo_inicio = -1
        self.tempo_fim = -1
        self.tempo_espera = 0

    def __repr__(self):
        return f"Processo(pid={self.pid}, burst={self.tempo_execucao})"


# ============================================================
# CLASSE: ResultadoSimulacao
# Guarda e exibe os resultados após a simulação
# ============================================================
class ResultadoSimulacao:
    def __init__(self):
        self.ordem_execucao = []           # sequência de execução (ex: [P1, P1, P2, P3...])
        self.tempos_execucao = {}          # tempo efetivo observado por processo
        self.tempo_medio_espera = 0.0

    def registrar_execucao(self, pid):
        """Registra que um processo foi executado em um instante"""
        self.ordem_execucao.append(pid)

    def registrar_tempo(self, processo):
        """Registra o tempo efetivo de execução de um processo"""
        # Tempo efetivo = desde que chegou até terminar (inclui espera, pausas, contexto)
        tempo_efetivo = processo.tempo_fim - processo.tempo_chegada
        self.tempos_execucao[processo.pid] = tempo_efetivo

    def calcular_tempo_medio_espera(self, processos):
        """Calcula o tempo médio de espera entre todos os processos"""
        if not processos:
            return 0.0
        total = sum(p.tempo_espera for p in processos)
        self.tempo_medio_espera = total / len(processos)
        return self.tempo_medio_espera

    def exibir(self, algoritmo_nome, mostrar_espera=False):
        """Imprime os resultados formatados no terminal"""
        print("\n" + "=" * 55)
        print(f"  RESULTADOS - {algoritmo_nome}")
        print("=" * 55)

        # Ordem de execução comprimida (agrupa consecutivos iguais)
        ordem_comprimida = []
        anterior = None
        for pid in self.ordem_execucao:
            if pid != anterior:
                ordem_comprimida.append(str(pid))
                anterior = pid
        print(f"  Ordem de execução : {' → '.join(ordem_comprimida)}")

        # Exibe tempo efetivo por processo
        print(f"\n  Tempo efetivo por processo:")
        for pid, tempo in sorted(self.tempos_execucao.items()):
            print(f"    PID {pid}: {tempo} unidades de tempo")

        # Tempo médio de espera (apenas FCFS e SJF não preemptivo)
        if mostrar_espera:
            print(f"\n  Tempo médio de espera: {self.tempo_medio_espera:.2f} unidades")

        print("=" * 55)


# ============================================================
# CLASSE: SimulacaoEscalonador
# Contém a lógica de cada algoritmo de escalonamento
# ============================================================
class SimulacaoEscalonador:
    def __init__(self, processos, algoritmo, quantum=2, tempo_troca_contexto=0):
        # Fazemos cópia dos processos para não alterar os originais
        self.processos = processos
        self.algoritmo = algoritmo          # string: 'FCFS', 'SJF_NP', 'SJF_P', 'RR'
        self.quantum = quantum
        self.ttc = tempo_troca_contexto     # TTC = Tempo de Troca de Contexto
        self.resultado = ResultadoSimulacao()

    def executar(self):
        """Decide qual algoritmo rodar baseado no atributo 'algoritmo'"""
        # Reseta todos os processos antes de simular
        for p in self.processos:
            p.resetar()

        if self.algoritmo == 'FCFS':
            self._fcfs()
        elif self.algoritmo == 'SJF_NP':
            self._sjf_nao_preemptivo()
        elif self.algoritmo == 'SJF_P':
            self._sjf_preemptivo()
        elif self.algoritmo == 'RR':
            self._round_robin()
        else:
            print("Algoritmo inválido!")

        return self.resultado

    # ----------------------------------------------------------
    # ALGORITMO 1: FCFS - First Come, First Served
    # Executa os processos na ordem em que chegaram
    # Não é preemptivo: uma vez iniciado, termina sem interrupção
    # ----------------------------------------------------------
    def _fcfs(self):
        tempo_atual = 0
        # Ordena por tempo de chegada (quem chegou primeiro executa primeiro)
        fila = sorted(self.processos, key=lambda p: p.tempo_chegada)

        for processo in fila:
            # Se o processo ainda não chegou, CPU fica ociosa
            if tempo_atual < processo.tempo_chegada:
                tempo_atual = processo.tempo_chegada

            # Aplica troca de contexto (exceto no primeiro processo)
            if processo != fila[0]:
                tempo_atual += self.ttc

            # Marca início do processo
            processo.tempo_inicio = tempo_atual

            # Calcula tempo de espera = quando começou - quando chegou
            processo.tempo_espera = processo.tempo_inicio - processo.tempo_chegada

            # Executa o processo completamente (sem preempção)
            for t in range(processo.tempo_execucao):
                self.resultado.registrar_execucao(processo.pid)
                tempo_atual += 1

            # Marca fim do processo
            processo.tempo_fim = tempo_atual
            self.resultado.registrar_tempo(processo)

        # Calcula e exibe tempo médio de espera
        self.resultado.calcular_tempo_medio_espera(self.processos)
        self.resultado.exibir("FCFS - First Come First Served", mostrar_espera=True)

    # ----------------------------------------------------------
    # ALGORITMO 2: SJF Não Preemptivo - Shortest Job First
    # Sempre escolhe o processo com menor burst time disponível
    # Não interrompe o processo em execução
    # ----------------------------------------------------------
    def _sjf_nao_preemptivo(self):
        tempo_atual = 0
        concluidos = 0
        n = len(self.processos)
        executados = []

        while concluidos < n:
            # Pega os processos que já chegaram e ainda não foram executados
            disponiveis = [
                p for p in self.processos
                if p.tempo_chegada <= tempo_atual and p.tempo_fim == -1
            ]

            if not disponiveis:
                # Nenhum processo disponível ainda, avança o tempo
                tempo_atual += 1
                continue

            # Escolhe o processo com menor tempo de execução (SJF)
            processo = min(disponiveis, key=lambda p: p.tempo_execucao)

            # Aplica TTC se não for o primeiro
            if executados:
                tempo_atual += self.ttc

            # Registra início
            processo.tempo_inicio = tempo_atual
            processo.tempo_espera = processo.tempo_inicio - processo.tempo_chegada

            # Executa completamente (não preemptivo)
            for t in range(processo.tempo_execucao):
                self.resultado.registrar_execucao(processo.pid)
                tempo_atual += 1

            # Registra fim
            processo.tempo_fim = tempo_atual
            self.resultado.registrar_tempo(processo)
            executados.append(processo)
            concluidos += 1

        self.resultado.calcular_tempo_medio_espera(self.processos)
        self.resultado.exibir("SJF Não Preemptivo", mostrar_espera=True)

    # ----------------------------------------------------------
    # ALGORITMO 3: SJF Preemptivo (SRTF - Shortest Remaining Time First)
    # A cada unidade de tempo, verifica se existe algum processo
    # com menor tempo restante que o em execução. Se sim, preempta.
    # ----------------------------------------------------------
    def _sjf_preemptivo(self):
        tempo_atual = 0
        concluidos = 0
        n = len(self.processos)
        ultimo_pid = None  # para controlar troca de contexto

        # Continua enquanto nem todos os processos terminaram
        while concluidos < n:
            # Processos disponiveis: ja chegaram e ainda tem tempo restante
            disponiveis = [
                p for p in self.processos
                if p.tempo_chegada <= tempo_atual and p.tempo_restante > 0
            ]

            if not disponiveis:
                tempo_atual += 1
                continue

            # Escolhe o processo com menor tempo RESTANTE
            processo_atual = min(disponiveis, key=lambda p: p.tempo_restante)

            # Verifica se houve troca de processo — aplica TTC
            if ultimo_pid is not None and ultimo_pid != processo_atual.pid:
                # Durante o TTC o tempo avanca, novos processos podem chegar
                tempo_atual += self.ttc

                # Apos o TTC, reavalia quem tem menor tempo restante
                # porque pode ter chegado alguem novo durante a troca
                disponiveis = [
                    p for p in self.processos
                    if p.tempo_chegada <= tempo_atual and p.tempo_restante > 0
                ]
                if disponiveis:
                    processo_atual = min(disponiveis, key=lambda p: p.tempo_restante)

            # Marca o inicio se for a primeira vez executando
            if processo_atual.tempo_inicio == -1:
                processo_atual.tempo_inicio = tempo_atual

            # Registra execucao de 1 unidade de tempo
            self.resultado.registrar_execucao(processo_atual.pid)
            processo_atual.tempo_restante -= 1
            ultimo_pid = processo_atual.pid
            tempo_atual += 1

            # Verifica se o processo terminou
            if processo_atual.tempo_restante == 0:
                processo_atual.tempo_fim = tempo_atual
                processo_atual.tempo_espera = (
                    processo_atual.tempo_fim
                    - processo_atual.tempo_chegada
                    - processo_atual.tempo_execucao
                )
                self.resultado.registrar_tempo(processo_atual)
                concluidos += 1

        self.resultado.exibir("SJF Preemptivo (SRTF)", mostrar_espera=False)

    # ----------------------------------------------------------
    # ALGORITMO 4: Round Robin
    # Cada processo recebe um quantum de tempo. Se não terminar,
    # volta para o final da fila e espera sua vez novamente.
    # ----------------------------------------------------------
    def _round_robin(self):
        tempo_atual = 0
        # Ordena por chegada mas NAO coloca todos na fila de uma vez
        # Processos so entram na fila quando realmente chegam
        nao_chegaram = sorted(self.processos, key=lambda p: p.tempo_chegada)
        fila = deque()
        ultimo_pid = None
        concluidos = 0
        n = len(self.processos)

        while concluidos < n:
            # Verifica quais processos ja chegaram e adiciona na fila
            novos = [p for p in nao_chegaram if p.tempo_chegada <= tempo_atual]
            for p in novos:
                fila.append(p)
                nao_chegaram.remove(p)

            # Se fila vazia, avanca o tempo ate o proximo processo chegar
            if not fila:
                tempo_atual = nao_chegaram[0].tempo_chegada
                continue

            processo = fila.popleft()

            # Aplica TTC se houve troca de processo
            if ultimo_pid is not None and ultimo_pid != processo.pid:
                tempo_atual += self.ttc

            # Marca inicio na primeira execucao
            if processo.tempo_inicio == -1:
                processo.tempo_inicio = tempo_atual

            # Calcula quanto tempo esse processo vai executar neste quantum
            tempo_exec = min(self.quantum, processo.tempo_restante)

            # Executa o quantum (ou o restante, o que for menor)
            for t in range(tempo_exec):
                self.resultado.registrar_execucao(processo.pid)
                tempo_atual += 1

                # Verifica se novos processos chegaram durante a execucao
                novos = [p for p in nao_chegaram if p.tempo_chegada <= tempo_atual]
                for p in novos:
                    fila.append(p)
                    nao_chegaram.remove(p)

            processo.tempo_restante -= tempo_exec
            ultimo_pid = processo.pid

            # Verifica se ainda tem trabalho a fazer
            if processo.tempo_restante > 0:
                # Processo ainda nao terminou: volta para o final da fila
                fila.append(processo)
            else:
                # Processo terminou
                processo.tempo_fim = tempo_atual
                processo.tempo_espera = (
                    processo.tempo_fim
                    - processo.tempo_chegada
                    - processo.tempo_execucao
                )
                self.resultado.registrar_tempo(processo)
                concluidos += 1

        self.resultado.exibir("Round Robin (RR)", mostrar_espera=False)


# ============================================================
# FUNÇÃO AUXILIAR: Coleta entradas do usuário
# ============================================================
def coletar_processos():
    """Lê os processos digitados pelo usuário no terminal"""
    print("\n--- Cadastro de Processos ---")
    n = int(input("Quantos processos? "))
    processos = []
    for i in range(n):
        pid = int(input(f"  PID do processo {i+1}: "))
        burst = int(input(f"  Tempo de execução do PID {pid}: "))
        chegada = int(input(f"  Tempo de chegada do PID {pid} (padrão 0): ") or 0)
        processos.append(Processo(pid, burst, chegada))
    return processos


def escolher_algoritmo():
    """Exibe o menu e retorna o algoritmo escolhido"""
    print("\n--- Política de Escalonamento ---")
    print("  1 - FCFS (First Come First Served)")
    print("  2 - SJF Não Preemptivo")
    print("  3 - SJF Preemptivo (SRTF)")
    print("  4 - Round Robin")
    opcao = input("Escolha (1-4): ")
    mapa = {'1': 'FCFS', '2': 'SJF_NP', '3': 'SJF_P', '4': 'RR'}
    return mapa.get(opcao, 'FCFS')


# ============================================================
# PROGRAMA PRINCIPAL
# ============================================================
def main():
    print("=" * 55)
    print("  SIMULADOR DE ESCALONAMENTO DE PROCESSOS")
    print("  Trabalho Prático I - Sistemas Operacionais")
    print("=" * 55)

    # Coleta os dados de entrada
    processos = coletar_processos()
    algoritmo = escolher_algoritmo()

    quantum = 2
    ttc = 0

    if algoritmo == 'RR':
        quantum = int(input("Informe o quantum: "))

    ttc = int(input("Informe o TTC (Tempo de Troca de Contexto, padrão 0): ") or 0)

    # Cria e executa a simulação
    simulacao = SimulacaoEscalonador(processos, algoritmo, quantum, ttc)
    simulacao.executar()


# Ponto de entrada do programa
if __name__ == "__main__":
    main()