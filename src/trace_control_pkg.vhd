-- =============================================================================
-- Mapa de registradores da Trace Control Interface 1.0
--
-- Deslocamentos, posições de bit e valores dos campos dos componentes de trace:
-- codificador (Core), destino em RAM, funil, PIB e ponte ATB (Peripherals). É o
-- mesmo mapa para a E-Trace e a N-Trace. Cada componente ocupa um bloco de 4 KiB
-- de registradores de 32 bits, lido e escrito por software e pelo Debug Module.
-- Deslocamentos são em bytes a partir da base do componente.
--
-- Os campos dos filtros e dos comparadores (0x400 a 0x7FF) são internos ao
-- codificador; aqui ficam só a base e o passo deles.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;

package trace_control_pkg is

    -- Comum aos componentes

    -- Bits de endereço do bloco de um componente, 4 KiB.
    constant TR_COMPONENT_ADDR_WIDTH : natural := 12;

    -- Registrador de controle de qualquer componente.
    constant TR_CONTROL : natural := 16#000#;
    -- Registrador de implementação de qualquer componente.
    constant TR_IMPL    : natural := 16#004#;

    -- Bit que ativa o componente (tr??Active).
    constant TR_CONTROL_ACTIVE_BIT : natural := 0;
    -- Bit que habilita o componente (tr??Enable).
    constant TR_CONTROL_ENABLE_BIT : natural := 1;
    -- Bit que diz que não há trace retido (tr??Empty).
    constant TR_CONTROL_EMPTY_BIT  : natural := 3;

    -- Primeiro bit da versão maior em tr??Impl.
    constant TR_IMPL_VER_MAJOR_LSB      : natural := 0;
    -- Primeiro bit da versão menor em tr??Impl.
    constant TR_IMPL_VER_MINOR_LSB      : natural := 4;
    -- Primeiro bit do tipo do componente em tr??Impl.
    constant TR_IMPL_COMP_TYPE_LSB      : natural := 8;
    -- Primeiro bit da versão maior do protocolo, só no codificador.
    constant TR_IMPL_PROTOCOL_MAJOR_LSB : natural := 16;
    -- Primeiro bit da versão menor do protocolo, só no codificador.
    constant TR_IMPL_PROTOCOL_MINOR_LSB : natural := 20;

    -- Campo de 4 bits de tr??Impl.
    subtype tr_nibble_st is std_logic_vector(3 downto 0);
    -- Registrador de 32 bits.
    subtype tr_reg_st is std_logic_vector(31 downto 0);

    -- Versão maior da interface de controle, 1.0.
    constant TR_VER_MAJOR : tr_nibble_st := x"1";
    -- Versão menor da interface de controle.
    constant TR_VER_MINOR : tr_nibble_st := x"0";

    -- Tipo do componente: codificador.
    constant TR_COMP_ENCODER    : tr_nibble_st := x"1";
    -- Tipo do componente: funil.
    constant TR_COMP_FUNNEL     : tr_nibble_st := x"8";
    -- Tipo do componente: destino em RAM.
    constant TR_COMP_RAM_SINK   : tr_nibble_st := x"9";
    -- Tipo do componente: PIB.
    constant TR_COMP_PIB_SINK   : tr_nibble_st := x"A";
    -- Tipo do componente: ponte ATB.
    constant TR_COMP_ATB_BRIDGE : tr_nibble_st := x"E";

    -- Codificador: registradores

    -- Controle do codificador (trTeControl).
    constant TR_TE_CONTROL       : natural := 16#000#;
    -- Implementação do codificador (trTeImpl).
    constant TR_TE_IMPL          : natural := 16#004#;
    -- Modos opcionais e identificação da fonte (trTeInstFeatures).
    constant TR_TE_INST_FEATURES : natural := 16#008#;
    -- Filtros que qualificam o trace de instruções (trTeInstFilters).
    constant TR_TE_INST_FILTERS  : natural := 16#00C#;
    -- Controle do trace de dados (trTeDataControl).
    constant TR_TE_DATA_CONTROL  : natural := 16#010#;
    -- Filtros que qualificam o trace de dados (trTeDataFilters).
    constant TR_TE_DATA_FILTERS  : natural := 16#01C#;
    -- Controle do carimbo de tempo (trTsControl), no codificador e no funil.
    constant TR_TS_CONTROL       : natural := 16#040#;
    -- Metade baixa do contador de tempo.
    constant TR_TS_COUNTER_LOW   : natural := 16#048#;
    -- Metade alta do contador de tempo.
    constant TR_TS_COUNTER_HIGH  : natural := 16#04C#;
    -- Controle dos gatilhos de depuração (trTeTrigDbgControl).
    constant TR_TE_TRIG_DBG      : natural := 16#050#;
    -- Gatilhos externos de entrada (trTeTrigExtInControl).
    constant TR_TE_TRIG_EXT_IN   : natural := 16#054#;
    -- Gatilhos externos de saída (trTeTrigExtOutControl).
    constant TR_TE_TRIG_EXT_OUT  : natural := 16#058#;
    -- Base dos registradores de filtro.
    constant TR_TE_FILTER_BASE   : natural := 16#400#;
    -- Base dos registradores de comparador.
    constant TR_TE_COMP_BASE     : natural := 16#600#;
    -- Bytes entre um filtro, ou comparador, e o seguinte.
    constant TR_TE_FILTER_STRIDE : natural := 16#20#;

    -- Codificador: campos de trTeControl

    -- Trace de instruções ligado.
    constant TR_TE_CONTROL_INST_TRACING_BIT      : natural := 2;
    -- Primeiro bit do modo de trace de instruções.
    constant TR_TE_CONTROL_INST_MODE_LSB         : natural := 4;
    -- Último bit do modo de trace de instruções.
    constant TR_TE_CONTROL_INST_MODE_MSB         : natural := 6;
    -- Envio de contexto e privilégio.
    constant TR_TE_CONTROL_CONTEXT_BIT           : natural := 9;
    -- Gatilhos de depuração ligam e desligam o trace.
    constant TR_TE_CONTROL_INST_TRIG_ENABLE_BIT  : natural := 11;
    -- Houve estouro ou parada do hart; escrever 1 limpa.
    constant TR_TE_CONTROL_STALL_OR_OVERFLOW_BIT : natural := 12;
    -- Parar o hart em vez de descartar.
    constant TR_TE_CONTROL_STALL_ENA_BIT         : natural := 13;
    -- Omitir o identificador da fonte.
    constant TR_TE_CONTROL_INHIBIT_SRC_BIT       : natural := 15;
    -- Primeiro bit do mecanismo de sincronização periódica.
    constant TR_TE_CONTROL_SYNC_MODE_LSB         : natural := 16;
    -- Último bit do mecanismo de sincronização periódica.
    constant TR_TE_CONTROL_SYNC_MODE_MSB         : natural := 17;
    -- Primeiro bit do intervalo de sincronização, 2**(valor + 4).
    constant TR_TE_CONTROL_SYNC_MAX_LSB          : natural := 20;
    -- Último bit do intervalo de sincronização.
    constant TR_TE_CONTROL_SYNC_MAX_MSB          : natural := 23;
    -- Primeiro bit do protocolo.
    constant TR_TE_CONTROL_FORMAT_LSB            : natural := 24;
    -- Último bit do protocolo.
    constant TR_TE_CONTROL_FORMAT_MSB            : natural := 26;

    -- Modo de trace de instruções.
    subtype tr_inst_mode_st is std_logic_vector(2 downto 0);
    -- Trace de instruções desligado.
    constant TR_INST_MODE_OFF     : tr_inst_mode_st := "000";
    -- Trace de desvios básico: o BTM da N-Trace.
    constant TR_INST_MODE_BRANCH  : tr_inst_mode_st := "011";
    -- Trace com histórico de desvios: o HTM da N-Trace e o único modo da E-Trace.
    constant TR_INST_MODE_HISTORY : tr_inst_mode_st := "110";

    -- Mecanismo de sincronização periódica.
    subtype tr_sync_mode_st is std_logic_vector(1 downto 0);
    -- Desligada.
    constant TR_SYNC_OFF       : tr_sync_mode_st := "00";
    -- Conta pacotes ou mensagens.
    constant TR_SYNC_PACKETS   : tr_sync_mode_st := "01";
    -- Conta ciclos do hart.
    constant TR_SYNC_CYCLES    : tr_sync_mode_st := "10";
    -- Conta meias-palavras retiradas.
    constant TR_SYNC_HALFWORDS : tr_sync_mode_st := "11";

    -- Protocolo do trace.
    subtype tr_format_st is std_logic_vector(2 downto 0);
    -- E-Trace.
    constant TR_FORMAT_ETRACE : tr_format_st := "000";
    -- N-Trace.
    constant TR_FORMAT_NTRACE : tr_format_st := "001";

    -- Versão maior do protocolo N-Trace 1.0 em trTeImpl.
    constant TR_NTRACE_PROTOCOL_MAJOR : tr_nibble_st := x"1";
    -- Versão menor do protocolo N-Trace 1.0 em trTeImpl.
    constant TR_NTRACE_PROTOCOL_MINOR : tr_nibble_st := x"0";

    -- Codificador: campos de trTeInstFeatures

    -- Endereços sempre inteiros.
    constant TR_TE_FEATURES_NO_ADDR_DIFF_BIT        : natural := 0;
    -- Omitir o endereço do tratador.
    constant TR_TE_FEATURES_NO_TRAP_ADDR_BIT        : natural := 1;
    -- Salto inferível pela instrução anterior.
    constant TR_TE_FEATURES_SEQUENTIAL_JUMP_BIT     : natural := 2;
    -- Retorno implícito.
    constant TR_TE_FEATURES_IMPLICIT_RETURN_BIT     : natural := 3;
    -- Preditor de desvios.
    constant TR_TE_FEATURES_BRANCH_PREDICTION_BIT   : natural := 4;
    -- Cache de destinos de salto.
    constant TR_TE_FEATURES_JUMP_TARGET_CACHE_BIT   : natural := 5;
    -- Primeiro bit do modo de retorno implícito, na ordem de dbg_trace_return_mode_t.
    constant TR_TE_FEATURES_IMPLICIT_RETURN_LSB     : natural := 6;
    -- Último bit do modo de retorno implícito.
    constant TR_TE_FEATURES_IMPLICIT_RETURN_MSB     : natural := 7;
    -- Histórico repetido.
    constant TR_TE_FEATURES_REPEATED_HISTORY_BIT    : natural := 8;
    -- Registrar também os saltos diretos.
    constant TR_TE_FEATURES_ALL_JUMPS_BIT           : natural := 9;
    -- Tratamento estendido dos bits altos do endereço.
    constant TR_TE_FEATURES_EXTEND_ADDR_MSB_BIT     : natural := 10;
    -- Primeiro bit do identificador da fonte.
    constant TR_TE_FEATURES_SRC_ID_LSB              : natural := 16;
    -- Último bit do identificador da fonte.
    constant TR_TE_FEATURES_SRC_ID_MSB              : natural := 27;
    -- Primeiro bit da largura do identificador da fonte, de 0 a 12.
    constant TR_TE_FEATURES_SRC_BITS_LSB            : natural := 28;
    -- Último bit da largura do identificador da fonte.
    constant TR_TE_FEATURES_SRC_BITS_MSB            : natural := 31;

    -- Codificador: campos de trTeDataControl

    -- O trace de dados existe.
    constant TR_TE_DATA_IMPLEMENTED_BIT       : natural := 0;
    -- Trace de dados ligado.
    constant TR_TE_DATA_TRACING_BIT           : natural := 1;
    -- Gatilhos ligam e desligam o trace de dados.
    constant TR_TE_DATA_TRIG_ENABLE_BIT       : natural := 2;
    -- Houve estouro ou parada do hart por causa dos dados.
    constant TR_TE_DATA_STALL_OR_OVERFLOW_BIT : natural := 3;
    -- Parar o hart em vez de perder dados.
    constant TR_TE_DATA_STALL_ENA_BIT         : natural := 4;
    -- Um pacote de dados foi descartado.
    constant TR_TE_DATA_DROP_BIT              : natural := 5;
    -- Permitir o descarte de dados para preservar o trace de instruções.
    constant TR_TE_DATA_DROP_ENA_BIT          : natural := 6;
    -- Omitir os valores.
    constant TR_TE_DATA_NO_VALUE_BIT          : natural := 16;
    -- Omitir os endereços.
    constant TR_TE_DATA_NO_ADDR_BIT           : natural := 17;
    -- Primeiro bit da compressão de endereço.
    constant TR_TE_DATA_ADDR_COMPRESS_LSB     : natural := 18;
    -- Último bit da compressão de endereço.
    constant TR_TE_DATA_ADDR_COMPRESS_MSB     : natural := 19;

    -- Compressão do endereço de dado.
    subtype tr_compress_st is std_logic_vector(1 downto 0);
    -- Endereço inteiro.
    constant TR_COMPRESS_NONE         : tr_compress_st := "00";
    -- XOR com o anterior.
    constant TR_COMPRESS_XOR          : tr_compress_st := "01";
    -- Diferença para o anterior.
    constant TR_COMPRESS_DIFFERENTIAL : tr_compress_st := "10";

    -- Carimbo de tempo: campos de trTsControl

    -- Ativa a unidade de tempo.
    constant TR_TS_ACTIVE_BIT       : natural := 0;
    -- O contador anda.
    constant TR_TS_COUNT_BIT        : natural := 1;
    -- Escrever 1 zera o contador.
    constant TR_TS_RESET_BIT        : natural := 2;
    -- O contador anda no modo de depuração.
    constant TR_TS_RUN_IN_DEBUG_BIT : natural := 3;
    -- Primeiro bit do modo.
    constant TR_TS_MODE_LSB         : natural := 4;
    -- Último bit do modo.
    constant TR_TS_MODE_MSB         : natural := 6;
    -- Primeiro bit do divisor, 2**(2 * valor).
    constant TR_TS_PRESCALE_LSB     : natural := 8;
    -- Último bit do divisor.
    constant TR_TS_PRESCALE_MSB     : natural := 9;
    -- Carimbo de tempo nos pacotes e mensagens.
    constant TR_TS_ENABLE_BIT       : natural := 15;
    -- Primeiro bit da largura do tempo.
    constant TR_TS_WIDTH_LSB        : natural := 24;
    -- Último bit da largura do tempo.
    constant TR_TS_WIDTH_MSB        : natural := 29;

    -- Origem do carimbo de tempo.
    subtype tr_ts_mode_st is std_logic_vector(2 downto 0);
    -- Sem tempo.
    constant TR_TS_MODE_NONE     : tr_ts_mode_st := "000";
    -- Valor vindo de fora.
    constant TR_TS_MODE_EXTERNAL : tr_ts_mode_st := "001";
    -- Contador com relógio fixo do sistema.
    constant TR_TS_MODE_SYSTEM   : tr_ts_mode_st := "010";
    -- Contador com o relógio do hart.
    constant TR_TS_MODE_CORE     : tr_ts_mode_st := "011";
    -- Contador de outro componente.
    constant TR_TS_MODE_SHARED   : tr_ts_mode_st := "100";

    -- Ação de um gatilho de depuração ou externo (campo action do mcontrol6)

    -- Valor de 4 bits da ação.
    subtype tr_action_st is std_logic_vector(3 downto 0);
    -- Liga o trace.
    constant TR_ACTION_TRACE_ON     : tr_action_st := x"2";
    -- Desliga o trace.
    constant TR_ACTION_TRACE_OFF    : tr_action_st := x"3";
    -- Pede um pacote com o endereço atual.
    constant TR_ACTION_TRACE_NOTIFY : tr_action_st := x"4";

    -- Destino em RAM: registradores

    -- Controle do destino em RAM (trRamControl).
    constant TR_RAM_CONTROL    : natural := 16#000#;
    -- Implementação (trRamImpl).
    constant TR_RAM_IMPL       : natural := 16#004#;
    -- Início do buffer circular, metade baixa.
    constant TR_RAM_START_LOW  : natural := 16#010#;
    -- Início do buffer circular, metade alta.
    constant TR_RAM_START_HIGH : natural := 16#014#;
    -- Endereço da última palavra do buffer, metade baixa.
    constant TR_RAM_LIMIT_LOW  : natural := 16#018#;
    -- Endereço da última palavra do buffer, metade alta.
    constant TR_RAM_LIMIT_HIGH : natural := 16#01C#;
    -- Ponteiro de escrita, metade baixa.
    constant TR_RAM_WP_LOW     : natural := 16#020#;
    -- Ponteiro de escrita, metade alta.
    constant TR_RAM_WP_HIGH    : natural := 16#024#;
    -- Ponteiro de leitura, metade baixa.
    constant TR_RAM_RP_LOW     : natural := 16#028#;
    -- Ponteiro de leitura, metade alta.
    constant TR_RAM_RP_HIGH    : natural := 16#02C#;
    -- Dado lido na posição do ponteiro de leitura.
    constant TR_RAM_DATA       : natural := 16#040#;

    -- Modo SMEM (memória do sistema) em vez de SRAM.
    constant TR_RAM_CONTROL_MODE_BIT          : natural := 4;
    -- Parar quando o buffer der a volta.
    constant TR_RAM_CONTROL_STOP_ON_WRAP_BIT  : natural := 8;
    -- Primeiro bit do formato da memória.
    constant TR_RAM_CONTROL_MEM_FORMAT_LSB    : natural := 9;
    -- Último bit do formato da memória.
    constant TR_RAM_CONTROL_MEM_FORMAT_MSB    : natural := 10;
    -- Primeiro bit do intervalo das sequências de alinhamento.
    constant TR_RAM_CONTROL_ASYNC_FREQ_LSB    : natural := 12;
    -- Último bit do intervalo das sequências de alinhamento.
    constant TR_RAM_CONTROL_ASYNC_FREQ_MSB    : natural := 14;
    -- O destino tem SRAM própria.
    constant TR_RAM_IMPL_HAS_SRAM_BIT         : natural := 12;
    -- O destino escreve na memória do sistema.
    constant TR_RAM_IMPL_HAS_SMEM_BIT         : natural := 13;
    -- Bit de trRamWPLow que diz que o buffer deu a volta.
    constant TR_RAM_WP_WRAP_BIT               : natural := 0;

    -- Funil: registradores

    -- Controle do funil (trFunnelControl).
    constant TR_FUNNEL_CONTROL   : natural := 16#000#;
    -- Implementação (trFunnelImpl).
    constant TR_FUNNEL_IMPL      : natural := 16#004#;
    -- Entradas desligadas, um bit por entrada (trFunnelDisInput).
    constant TR_FUNNEL_DIS_INPUT : natural := 16#008#;
    -- Número máximo de entradas que trFunnelDisInput descreve.
    constant TR_FUNNEL_MAX_INPUTS : natural := 16;

    -- PIB: registradores e campos

    -- Controle do PIB (trPibControl).
    constant TR_PIB_CONTROL : natural := 16#000#;
    -- Implementação (trPibImpl).
    constant TR_PIB_IMPL    : natural := 16#004#;

    -- Primeiro bit do modo dos pinos.
    constant TR_PIB_CONTROL_MODE_LSB        : natural := 4;
    -- Último bit do modo dos pinos.
    constant TR_PIB_CONTROL_MODE_MSB        : natural := 7;
    -- Relógio de trace no centro do bit.
    constant TR_PIB_CONTROL_CLK_CENTER_BIT  : natural := 8;
    -- Envia o padrão de calibração.
    constant TR_PIB_CONTROL_CALIBRATE_BIT   : natural := 9;
    -- Primeiro bit do intervalo das sequências de alinhamento.
    constant TR_PIB_CONTROL_ASYNC_FREQ_LSB  : natural := 12;
    -- Último bit do intervalo das sequências de alinhamento.
    constant TR_PIB_CONTROL_ASYNC_FREQ_MSB  : natural := 14;
    -- Primeiro bit do divisor do relógio, divisão por valor + 1.
    constant TR_PIB_CONTROL_DIVIDER_LSB     : natural := 16;
    -- Último bit do divisor do relógio.
    constant TR_PIB_CONTROL_DIVIDER_MSB     : natural := 31;

    -- Modo dos pinos (trPibMode).
    subtype tr_pib_mode_st is std_logic_vector(3 downto 0);
    -- Desligado.
    constant TR_PIB_MODE_OFF            : tr_pib_mode_st := x"0";
    -- Serial com código Manchester.
    constant TR_PIB_MODE_SWT_MANCHESTER : tr_pib_mode_st := x"4";
    -- Serial no formato de UART.
    constant TR_PIB_MODE_SWT_UART       : tr_pib_mode_st := x"5";
    -- Relógio e 1 pino de dados.
    constant TR_PIB_MODE_PARALLEL_1     : tr_pib_mode_st := x"8";
    -- Relógio e 2 pinos de dados.
    constant TR_PIB_MODE_PARALLEL_2     : tr_pib_mode_st := x"9";
    -- Relógio e 4 pinos de dados.
    constant TR_PIB_MODE_PARALLEL_4     : tr_pib_mode_st := x"A";
    -- Relógio e 8 pinos de dados.
    constant TR_PIB_MODE_PARALLEL_8     : tr_pib_mode_st := x"B";
    -- Relógio e 16 pinos de dados.
    constant TR_PIB_MODE_PARALLEL_16    : tr_pib_mode_st := x"C";

    -- Ponte ATB: registradores e campos

    -- Controle da ponte (trAtbBridgeControl).
    constant TR_ATB_CONTROL : natural := 16#000#;
    -- Implementação (trAtbBridgeImpl).
    constant TR_ATB_IMPL    : natural := 16#004#;
    -- Primeiro bit do identificador no barramento ATB.
    constant TR_ATB_CONTROL_ID_LSB : natural := 8;
    -- Último bit do identificador no barramento ATB.
    constant TR_ATB_CONTROL_ID_MSB : natural := 14;

    -- Monta o valor de tr??Impl da interface 1.0 para o tipo de componente, com os demais bits em zero.
    function tr_impl_value (
        comp_type : tr_nibble_st
    ) return tr_reg_st;

end package trace_control_pkg;

package body trace_control_pkg is

    function tr_impl_value (
        comp_type : tr_nibble_st
    ) return tr_reg_st is

        -- Registrador em montagem.
        variable value : tr_reg_st := (others => '0');

    begin

        value(TR_IMPL_VER_MAJOR_LSB + 3 downto TR_IMPL_VER_MAJOR_LSB) := TR_VER_MAJOR;
        value(TR_IMPL_VER_MINOR_LSB + 3 downto TR_IMPL_VER_MINOR_LSB) := TR_VER_MINOR;
        value(TR_IMPL_COMP_TYPE_LSB + 3 downto TR_IMPL_COMP_TYPE_LSB) := comp_type;

        return value;

    end function tr_impl_value;

end package body trace_control_pkg;
