-- =============================================================================
-- Interface entre o hart e o codificador de trace (RHTI 1.0)
--
-- Larguras, codificações e registros dos sinais que o hart entrega ao
-- codificador (RISC-V Hart to Trace Encoder Interface 1.0), usados pela E-Trace
-- e pela N-Trace. O hart retira uma instrução por ciclo, então há um só bloco
-- por ciclo (iretire e ilastsize de um bit) e um só acesso a dados, na forma
-- unificada. O itype tem sempre 4 bits, que o retorno implícito exige.
--
-- Sem instrução nem acesso no ciclo, o hart entrega RHTI_INSTR_NONE e
-- RHTI_DATA_NONE nos campos de retirada. Numa instrução de vários acessos
-- (Zcmp e os pares de Zilsd e Zclsd), dretire sobe antes da retirada, e os
-- campos do registro de instrução valem com dretire em '1' mesmo com iretire
-- em '0'.
--
-- As larguras que dependem da configuração saem do config_pkg (XLEN e
-- ISA_ZCA). Este pacote não gera lógica.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use work.utils_pkg.all;
use work.config_pkg.all;

package rhti_pkg is

    -- Larguras (parâmetros da norma)

    -- itype_width_p: tipo da instrução em 4 bits.
    constant RHTI_ITYPE_WIDTH   : natural := 4;
    -- ecause_width_p: causa da exceção ou da interrupção.
    constant RHTI_ECAUSE_WIDTH  : natural := 5;
    -- privilege_width_p: modos U e M; o modo de depuração sai em trcstate.
    constant RHTI_PRIV_WIDTH    : natural := 2;
    -- context_width_p: contexto informado pelo hart; os pacotes levam DBG_TRACE_CONTEXT_BITS dele.
    constant RHTI_CONTEXT_WIDTH : natural := 32;
    -- ctype_width_p: forma de reportar o contexto.
    constant RHTI_CTYPE_WIDTH   : natural := 2;
    -- time_width_p máximo; o codificador usa os DBG_TRACE_TIME_BITS bits baixos.
    constant RHTI_TIME_WIDTH    : natural := 48;
    -- iaddress_lsb_p: primeiro bit de endereço que o trace informa, 1 com instruções comprimidas e 2 sem elas.
    constant RHTI_IADDR_LSB     : natural := pick(ISA_ZCA, 1, 2);
    -- Entradas de gatilho: início, fim e notificação.
    constant RHTI_TRIGGER_WIDTH : natural := 3;
    -- trcstate: estado do trace.
    constant RHTI_TRCSTATE_WIDTH : natural := 2;
    -- dtype_width_p: tipo do acesso a dados.
    constant RHTI_DTYPE_WIDTH   : natural := 4;
    -- dsize_width_p: o acesso tem 2**dsize bytes, até 8.
    constant RHTI_DSIZE_WIDTH   : natural := 2;
    -- data_width_p da forma unificada: valor ou operando na metade baixa, dado lido de CSR ou atômica na alta.
    constant RHTI_DATA_WIDTH    : natural := 2 * XLEN;

    -- Subtipos dos campos

    -- Tipo da instrução (itype).
    subtype rhti_itype_st is std_logic_vector(RHTI_ITYPE_WIDTH - 1 downto 0);
    -- Causa (cause).
    subtype rhti_ecause_st is std_logic_vector(RHTI_ECAUSE_WIDTH - 1 downto 0);
    -- Privilégio (priv).
    subtype rhti_priv_st is std_logic_vector(RHTI_PRIV_WIDTH - 1 downto 0);
    -- Contexto (context, palavra reservada em VHDL).
    subtype rhti_context_st is std_logic_vector(RHTI_CONTEXT_WIDTH - 1 downto 0);
    -- Forma de reportar o contexto (ctype).
    subtype rhti_ctype_st is std_logic_vector(RHTI_CTYPE_WIDTH - 1 downto 0);
    -- Carimbo de tempo (time).
    subtype rhti_time_st is std_logic_vector(RHTI_TIME_WIDTH - 1 downto 0);
    -- Gatilhos (trigger).
    subtype rhti_trigger_st is std_logic_vector(RHTI_TRIGGER_WIDTH - 1 downto 0);
    -- Estado do trace (trcstate).
    subtype rhti_trcstate_st is std_logic_vector(RHTI_TRCSTATE_WIDTH - 1 downto 0);
    -- Tipo do acesso a dados (dtype).
    subtype rhti_dtype_st is std_logic_vector(RHTI_DTYPE_WIDTH - 1 downto 0);
    -- Tamanho do acesso a dados (dsize).
    subtype rhti_dsize_st is std_logic_vector(RHTI_DSIZE_WIDTH - 1 downto 0);
    -- Dado do acesso (data).
    subtype rhti_data_st is std_logic_vector(RHTI_DATA_WIDTH - 1 downto 0);

    -- Valores de itype (tabela 5 da norma)

    -- Nenhum dos demais tipos.
    constant RHTI_ITYPE_OTHER                  : rhti_itype_st := "0000";
    -- Exceção tomada depois da última instrução do bloco.
    constant RHTI_ITYPE_EXCEPTION              : rhti_itype_st := "0001";
    -- Interrupção tomada depois da última instrução do bloco.
    constant RHTI_ITYPE_INTERRUPT              : rhti_itype_st := "0010";
    -- Retorno de trap (mret).
    constant RHTI_ITYPE_TRAP_RETURN            : rhti_itype_st := "0011";
    -- Desvio condicional não tomado.
    constant RHTI_ITYPE_NOT_TAKEN_BRANCH       : rhti_itype_st := "0100";
    -- Desvio condicional tomado.
    constant RHTI_ITYPE_TAKEN_BRANCH           : rhti_itype_st := "0101";
    -- Chamada com destino não inferível.
    constant RHTI_ITYPE_UNINFERABLE_CALL       : rhti_itype_st := "1000";
    -- Chamada com destino inferível.
    constant RHTI_ITYPE_INFERABLE_CALL         : rhti_itype_st := "1001";
    -- Salto sem ligação com destino não inferível.
    constant RHTI_ITYPE_UNINFERABLE_JUMP       : rhti_itype_st := "1010";
    -- Salto sem ligação com destino inferível.
    constant RHTI_ITYPE_INFERABLE_JUMP         : rhti_itype_st := "1011";
    -- Troca de corrotina.
    constant RHTI_ITYPE_COROUTINE_SWAP         : rhti_itype_st := "1100";
    -- Retorno de função.
    constant RHTI_ITYPE_RETURN                 : rhti_itype_st := "1101";
    -- Outro salto com ligação e destino não inferível.
    constant RHTI_ITYPE_OTHER_UNINFERABLE_JUMP : rhti_itype_st := "1110";
    -- Outro salto com ligação e destino inferível.
    constant RHTI_ITYPE_OTHER_INFERABLE_JUMP   : rhti_itype_st := "1111";

    -- Valores de priv (tabela 6 da norma)

    -- Modo usuário.
    constant RHTI_PRIV_USER    : rhti_priv_st := "00";
    -- Modo máquina.
    constant RHTI_PRIV_MACHINE : rhti_priv_st := "11";

    -- Valores de ctype (tabela 7 da norma)

    -- Não reportar o contexto.
    constant RHTI_CTYPE_UNREPORTED    : rhti_ctype_st := "00";
    -- Reportar o contexto sem o endereço.
    constant RHTI_CTYPE_IMPRECISE     : rhti_ctype_st := "01";
    -- Reportar o contexto e o endereço da primeira instrução do bloco.
    constant RHTI_CTYPE_PRECISE       : rhti_ctype_st := "10";
    -- Reportar como descontinuidade assíncrona.
    constant RHTI_CTYPE_DISCONTINUITY : rhti_ctype_st := "11";

    -- Índices do vetor de gatilhos (ações 2, 3 e 4 dos gatilhos de depuração)

    -- Pulso que liga o trace.
    constant RHTI_TRIGGER_ON_BIT     : natural := 0;
    -- Pulso que desliga o trace.
    constant RHTI_TRIGGER_OFF_BIT    : natural := 1;
    -- Pulso que pede um pacote com o endereço da instrução.
    constant RHTI_TRIGGER_NOTIFY_BIT : natural := 2;

    -- Valores de trcstate (tabela 14 da norma); com mais de um motivo, vale o menor diferente de zero

    -- O hart não inibe o trace.
    constant RHTI_TRCSTATE_ON             : rhti_trcstate_st := "00";
    -- Trace inibido porque o hart está no modo de depuração.
    constant RHTI_TRCSTATE_DEBUG          : rhti_trcstate_st := "01";
    -- Trace inibido por segurança.
    constant RHTI_TRCSTATE_SECURITY       : rhti_trcstate_st := "10";
    -- Espera sem limite (wfi).
    constant RHTI_TRCSTATE_UNBOUNDED_WAIT : rhti_trcstate_st := "11";

    -- Valores de dtype (tabela 13 da norma)

    -- Load.
    constant RHTI_DTYPE_LOAD          : rhti_dtype_st := "0000";
    -- Store.
    constant RHTI_DTYPE_STORE         : rhti_dtype_st := "0001";
    -- Load de uma instrução de vários acessos.
    constant RHTI_DTYPE_MULTI_LOAD    : rhti_dtype_st := "0010";
    -- Store de uma instrução de vários acessos.
    constant RHTI_DTYPE_MULTI_STORE   : rhti_dtype_st := "0011";
    -- CSR lido e escrito.
    constant RHTI_DTYPE_CSR_READWRITE : rhti_dtype_st := "0100";
    -- CSR lido com bits ligados.
    constant RHTI_DTYPE_CSR_READSET   : rhti_dtype_st := "0101";
    -- CSR lido com bits desligados.
    constant RHTI_DTYPE_CSR_READCLEAR : rhti_dtype_st := "0110";
    -- Falha de compare-and-swap.
    constant RHTI_DTYPE_CAS_FAILURE   : rhti_dtype_st := "0111";
    -- Atômica de troca.
    constant RHTI_DTYPE_ATOMIC_SWAP   : rhti_dtype_st := "1000";
    -- Atômica de soma.
    constant RHTI_DTYPE_ATOMIC_ADD    : rhti_dtype_st := "1001";
    -- Atômica E.
    constant RHTI_DTYPE_ATOMIC_AND    : rhti_dtype_st := "1010";
    -- Atômica OU.
    constant RHTI_DTYPE_ATOMIC_OR     : rhti_dtype_st := "1011";
    -- Atômica OU exclusivo.
    constant RHTI_DTYPE_ATOMIC_XOR    : rhti_dtype_st := "1100";
    -- Atômica de máximo.
    constant RHTI_DTYPE_ATOMIC_MAX    : rhti_dtype_st := "1101";
    -- Atômica de mínimo.
    constant RHTI_DTYPE_ATOMIC_MIN    : rhti_dtype_st := "1110";
    -- Falha de store condicional.
    constant RHTI_DTYPE_SC_FAILURE    : rhti_dtype_st := "1111";

    -- Registros

    -- Interface de instruções, uma por hart, com os nomes de sinal da norma.
    type rhti_instr_t is record
        -- Há uma instrução retirada neste ciclo.
        iretire   : std_logic;
        -- Tamanho da instrução retirada: 2**ilastsize meias-palavras ('0' 16 bits, '1' 32 bits).
        ilastsize : std_logic;
        -- Tipo da instrução.
        itype     : rhti_itype_st;
        -- Endereço da instrução, ou da que causou a exceção.
        iaddr     : word_st;
        -- Privilégio da instrução.
        priv      : rhti_priv_st;
        -- Causa, válida com itype de exceção ou de interrupção.
        cause     : rhti_ecause_st;
        -- Valor do trap, válido com itype de exceção.
        tval      : word_st;
        -- Contexto (context na norma).
        ctx       : rhti_context_st;
        -- Forma de reportar o contexto.
        ctype     : rhti_ctype_st;
        -- Carimbo de tempo do hart (time na norma).
        timestamp : rhti_time_st;
        -- O salto é inferível pela instrução anterior (auipc ou lui).
        sijump    : std_logic;
        -- Gatilhos de depuração com ação de trace.
        trigger   : rhti_trigger_st;
        -- Estado do trace; independe de iretire.
        trcstate  : rhti_trcstate_st;
    end record rhti_instr_t;

    -- Ciclo sem instrução retirada e sem inibição.
    constant RHTI_INSTR_NONE : rhti_instr_t := (
        iretire   => '0',
        ilastsize => '0',
        itype     => RHTI_ITYPE_OTHER,
        iaddr     => (others => '0'),
        priv      => RHTI_PRIV_MACHINE,
        cause     => (others => '0'),
        tval      => (others => '0'),
        ctx       => (others => '0'),
        ctype     => RHTI_CTYPE_UNREPORTED,
        timestamp => (others => '0'),
        sijump    => '0',
        trigger   => (others => '0'),
        trcstate  => RHTI_TRCSTATE_ON
    );

    -- Interface de dados na forma unificada; só existe com DBG_TRACE_DATA.
    type rhti_data_t is record
        -- Há um acesso a dados neste ciclo; os demais campos só valem com ele em '1'.
        dretire : std_logic;
        -- Tipo do acesso.
        dtype   : rhti_dtype_st;
        -- Endereço em bytes, ou o número do CSR.
        daddr   : word_st;
        -- Tamanho do acesso, 2**dsize bytes.
        dsize   : rhti_dsize_st;
        -- Valor ou operando na metade baixa; dado lido de CSR ou atômica na metade alta.
        data    : rhti_data_st;
    end record rhti_data_t;

    -- Ciclo sem acesso a dados.
    constant RHTI_DATA_NONE : rhti_data_t := (
        dretire => '0',
        dtype   => RHTI_DTYPE_LOAD,
        daddr   => (others => '0'),
        dsize   => (others => '0'),
        data    => (others => '0')
    );

end package rhti_pkg;
