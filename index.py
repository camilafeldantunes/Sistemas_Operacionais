

def main():
    quant_processos = int(input("Digite a quantidade de processos que vão ser executados"))

    for i in range(quant_processos):
        pid = int(input(f"Digite o pid do processo {i}: "))
        temp_execucao = int(input("Digite o tempo de execução do processo: "))


main()
