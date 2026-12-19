-- =============================================================================
-- Fluxo de trace entre codificador, funil e destinos
--
-- Registro do caminho que leva os pacotes (E-Trace) ou as mensagens (N-Trace)
-- do codificador ao funil, ao destino em RAM, ao PIB e à ponte ATB, e as
-- constantes de enquadramento que esses blocos precisam conhecer: o envelope
-- dos pacotes (Unformatted Trace and Diagnostic Data Packet Encapsulation 1.0)
-- e os bits MSEO da N-Trace 1.0.
--
-- Protocolo do fluxo: o produtor mantém o registro com valid em '1' até o
-- consumidor responder com um sinal ready em '1', no sentido contrário. Cada
-- pacote ou mensagem começa no byte 0 de uma transferência, só a última pode
-- ser parcial e ela leva last em '1'. Um pacote começado não é intercalado com
-- outro, então o funil só troca de entrada depois de last.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use work.utils_pkg.all;
use work.config_pkg.all;

package trace_stream_pkg is

    -- Fluxo

    -- Bytes por transferência.
    constant TRACE_STREAM_BYTES      : natural := 4;
    -- Largura em bits dos dados de uma transferência.
    constant TRACE_STREAM_DATA_WIDTH : natural := 8 * TRACE_STREAM_BYTES;

    -- Um byte do trace.
    subtype trace_byte_st is std_logic_vector(7 downto 0);
    -- Dados de uma transferência, o primeiro byte nos bits 7 a 0.
    subtype trace_data_st is std_logic_vector(TRACE_STREAM_DATA_WIDTH - 1 downto 0);
    -- Número de bytes válidos menos um, como o ATBYTES do ATB.
    subtype trace_bytes_st is std_logic_vector(1 downto 0);

    -- Uma transferência do fluxo, do produtor para o consumidor.
    type trace_stream_t is record
        -- A transferência é válida.
        valid : std_logic;
        -- É a última transferência do pacote ou da mensagem.
        last  : std_logic;
        -- Bytes válidos menos um, a partir do byte 0; menor que 3 só com last em '1'.
        bytes : trace_bytes_st;
        -- Os bytes do trace.
        data  : trace_data_st;
    end record trace_stream_t;

    -- Fluxo parado.
    constant TRACE_STREAM_NONE : trace_stream_t := (
        valid => '0',
        last  => '0',
        bytes => (others => '0'),
        data  => (others => '0')
    );

    -- Várias fontes, como as entradas do funil.
    type trace_stream_array_t is array (natural range <>) of trace_stream_t;

    -- Envelope dos pacotes da E-Trace

    -- Bits do campo length do cabeçalho, nos bits baixos dele.
    constant TRACE_ENCAP_LENGTH_WIDTH : natural := 5;
    -- Maior carga, em bytes, que o campo length descreve.
    constant TRACE_ENCAP_MAX_PAYLOAD  : natural := 31;
    -- Primeiro bit do campo flow do cabeçalho.
    constant TRACE_ENCAP_FLOW_LSB     : natural := 5;
    -- Último bit do campo flow do cabeçalho.
    constant TRACE_ENCAP_FLOW_MSB     : natural := 6;
    -- Bit extend do cabeçalho: há carimbo de tempo.
    constant TRACE_ENCAP_EXTEND_BIT   : natural := 7;
    -- Pacote nulo de ociosidade (null.idle).
    constant TRACE_ENCAP_NULL_IDLE    : trace_byte_st := x"00";
    -- Pacote nulo de alinhamento (null.alignment), o último antes de um pacote num fluxo sem quadros.
    constant TRACE_ENCAP_NULL_ALIGN   : trace_byte_st := x"80";
    -- Bits do campo type da carga, presente só quando há trace de dados.
    constant TRACE_ENCAP_TYPE_WIDTH   : natural := pick(DBG_TRACE_DATA, 1, 0);
    -- Valor de type num pacote de instrução.
    constant TRACE_ENCAP_TYPE_INSTR   : std_logic := '0';
    -- Valor de type num pacote de dados.
    constant TRACE_ENCAP_TYPE_DATA    : std_logic := '1';

    -- Mensagens da N-Trace: MSEO nos bits 1 e 0 de cada byte, MDO nos bits 7 a 2

    -- Bits de MSEO por byte.
    constant TRACE_MSEO_WIDTH : natural := 2;
    -- Bits de MDO por byte.
    constant TRACE_MDO_WIDTH  : natural := 6;

    -- Valor de MSEO.
    subtype trace_mseo_st is std_logic_vector(TRACE_MSEO_WIDTH - 1 downto 0);

    -- Início ou meio de um campo.
    constant TRACE_MSEO_NORMAL      : trace_mseo_st := "00";
    -- Fim de um campo de tamanho variável.
    constant TRACE_MSEO_END_FIELD   : trace_mseo_st := "01";
    -- Reservado.
    constant TRACE_MSEO_RESERVED    : trace_mseo_st := "10";
    -- Fim da mensagem.
    constant TRACE_MSEO_END_MESSAGE : trace_mseo_st := "11";
    -- Byte de ociosidade entre mensagens.
    constant TRACE_NTRACE_IDLE      : trace_byte_st := x"FF";
    -- Maior mensagem padrão, em bytes.
    constant TRACE_NTRACE_MAX_BYTES : natural := 38;

    -- Devolve o byte de ociosidade do protocolo, com que um destino completa a última palavra.
    function trace_idle_byte (
        fmt : dbg_trace_format_t
    ) return trace_byte_st;

    -- Devolve quantos pacotes null.idle antecedem o null.alignment numa sequência de sincronização da E-Trace,
    -- com time_bytes de carimbo de tempo no cabeçalho e source_bytes inteiros de srcID.
    function trace_sync_nulls (
        time_bytes   : natural;
        source_bytes : natural
    ) return natural;

end package trace_stream_pkg;

package body trace_stream_pkg is

    function trace_idle_byte (
        fmt : dbg_trace_format_t
    ) return trace_byte_st is
    begin

        if fmt = NTRACE then
            return TRACE_NTRACE_IDLE;
        end if;

        return TRACE_ENCAP_NULL_IDLE;

    end function trace_idle_byte;

    function trace_sync_nulls (
        time_bytes   : natural;
        source_bytes : natural
    ) return natural is
    begin

        return TRACE_ENCAP_MAX_PAYLOAD + time_bytes + source_bytes;

    end function trace_sync_nulls;

end package body trace_stream_pkg;
