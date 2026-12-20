-- =============================================================================
-- Invólucro de teste dos pacotes de trace
--
-- Confere o rhti_pkg, o trace_stream_pkg e o trace_control_pkg contra os
-- números das tabelas da RHTI 1.0, da E-Trace 2.1, do envelope 1.0, da N-Trace
-- 1.0 e da Trace Control Interface 1.0, e a ordem dos tipos enumerados do
-- config_pkg contra os valores dos campos. Os generics dizem o que as larguras
-- derivadas devem valer na configuração elaborada. Uma diferença interrompe a
-- simulação; sem nenhuma, o_ok sobe.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.config_pkg.all;
use work.rhti_pkg.all;
use work.trace_stream_pkg.all;
use work.trace_control_pkg.all;

entity trace_pkg_tb is
    generic (
        -- XLEN esperado.
        exp_xlen       : natural := 32;
        -- iaddress_lsb_p esperado.
        exp_iaddr_lsb  : natural := 2;
        -- Largura esperada do campo type do envelope.
        exp_type_width : natural := 0
    );
    port (
        -- '1' depois de todas as conferências.
        o_ok : out   std_logic
    );
end entity trace_pkg_tb;

architecture rtl of trace_pkg_tb is

    -- Uma lista de números esperados ou obtidos.
    type number_array_t is array (natural range <>) of natural;

    -- Interrompe a simulação quando um número difere do da norma.

    procedure check (
        name     : in string;
        actual   : in number_array_t;
        expected : in number_array_t
    ) is

        -- Os dois vetores reindexados a partir de zero.
        alias got  : number_array_t(0 to actual'length - 1) is actual;
        -- Os números da norma.
        alias want : number_array_t(0 to expected'length - 1) is expected;

    begin

        assert actual'length = expected'length
            report name & ": quantidade diferente"
            severity failure;

        for i in got'range loop

            assert got(i) = want(i)
                report name & ": item " & integer'image(i) & " vale " & integer'image(got(i))
                       & " e devia valer " & integer'image(want(i))
                severity failure;

        end loop;

    end procedure check;

    -- Valor sem sinal de um campo.

    function num (
        field : std_logic_vector
    ) return natural is
    begin

        return to_integer(unsigned(field));

    end function num;

begin

    proc_check : process is

        -- Fontes de um funil de duas entradas.
        variable sources : trace_stream_array_t(0 to 1) := (others => TRACE_STREAM_NONE);

    begin

        o_ok <= '0';

        check("larguras derivadas", (RHTI_DATA_WIDTH, RHTI_IADDR_LSB, TRACE_ENCAP_TYPE_WIDTH),
              (2 * exp_xlen, exp_iaddr_lsb, exp_type_width));
        check("registro de instrucoes",
              (RHTI_INSTR_NONE.iaddr'length, RHTI_INSTR_NONE.tval'length, RHTI_INSTR_NONE.itype'length,
               RHTI_INSTR_NONE.cause'length, RHTI_INSTR_NONE.priv'length, RHTI_INSTR_NONE.timestamp'length,
               RHTI_INSTR_NONE.ctx'length, RHTI_INSTR_NONE.ctype'length, RHTI_INSTR_NONE.trigger'length,
               RHTI_INSTR_NONE.trcstate'length),
              (exp_xlen, exp_xlen, 4, 5, 2, 48, 32, 2, 3, 2));
        check("registro de dados",
              (RHTI_DATA_NONE.daddr'length, RHTI_DATA_NONE.data'length, RHTI_DATA_NONE.dtype'length,
               RHTI_DATA_NONE.dsize'length),
              (exp_xlen, 2 * exp_xlen, 4, 2));
        assert RHTI_INSTR_NONE.iretire = '0' and RHTI_DATA_NONE.dretire = '0'
            report "registros parados com retirada"
            severity failure;
        -- Em repouso: modo máquina, sem inibição do trace e o resto zerado.
        assert RHTI_INSTR_NONE.ilastsize = '0' and RHTI_INSTR_NONE.itype = "0000" and RHTI_INSTR_NONE.priv = "11"
               and RHTI_INSTR_NONE.sijump = '0' and RHTI_INSTR_NONE.ctype = "00" and RHTI_INSTR_NONE.trcstate = "00"
               and RHTI_INSTR_NONE.trigger = "000" and unsigned(RHTI_INSTR_NONE.iaddr) = 0
               and unsigned(RHTI_INSTR_NONE.tval) = 0 and unsigned(RHTI_INSTR_NONE.cause) = 0
               and unsigned(RHTI_INSTR_NONE.ctx) = 0 and unsigned(RHTI_INSTR_NONE.timestamp) = 0
            report "registro de instrucoes parado com valor"
            severity failure;
        assert RHTI_DATA_NONE.dtype = "0000" and unsigned(RHTI_DATA_NONE.daddr) = 0
               and unsigned(RHTI_DATA_NONE.dsize) = 0 and unsigned(RHTI_DATA_NONE.data) = 0
            report "registro de dados parado com valor"
            severity failure;

        check("itype",
              (num(RHTI_ITYPE_OTHER), num(RHTI_ITYPE_EXCEPTION), num(RHTI_ITYPE_INTERRUPT),
               num(RHTI_ITYPE_TRAP_RETURN), num(RHTI_ITYPE_NOT_TAKEN_BRANCH), num(RHTI_ITYPE_TAKEN_BRANCH),
               num(RHTI_ITYPE_UNINFERABLE_CALL), num(RHTI_ITYPE_INFERABLE_CALL), num(RHTI_ITYPE_UNINFERABLE_JUMP),
               num(RHTI_ITYPE_INFERABLE_JUMP), num(RHTI_ITYPE_COROUTINE_SWAP), num(RHTI_ITYPE_RETURN),
               num(RHTI_ITYPE_OTHER_UNINFERABLE_JUMP), num(RHTI_ITYPE_OTHER_INFERABLE_JUMP)),
              (0, 1, 2, 3, 4, 5, 8, 9, 10, 11, 12, 13, 14, 15));
        check("priv, ctype e trcstate",
              (num(RHTI_PRIV_USER), num(RHTI_PRIV_MACHINE), num(RHTI_CTYPE_UNREPORTED), num(RHTI_CTYPE_IMPRECISE),
               num(RHTI_CTYPE_PRECISE), num(RHTI_CTYPE_DISCONTINUITY), num(RHTI_TRCSTATE_ON),
               num(RHTI_TRCSTATE_DEBUG), num(RHTI_TRCSTATE_SECURITY), num(RHTI_TRCSTATE_UNBOUNDED_WAIT)),
              (0, 3, 0, 1, 2, 3, 0, 1, 2, 3));
        check("gatilhos", (RHTI_TRIGGER_ON_BIT, RHTI_TRIGGER_OFF_BIT, RHTI_TRIGGER_NOTIFY_BIT), (0, 1, 2));
        check("dtype",
              (num(RHTI_DTYPE_LOAD), num(RHTI_DTYPE_STORE), num(RHTI_DTYPE_MULTI_LOAD),
               num(RHTI_DTYPE_MULTI_STORE), num(RHTI_DTYPE_CSR_READWRITE), num(RHTI_DTYPE_CSR_READSET),
               num(RHTI_DTYPE_CSR_READCLEAR), num(RHTI_DTYPE_CAS_FAILURE), num(RHTI_DTYPE_ATOMIC_SWAP),
               num(RHTI_DTYPE_ATOMIC_ADD), num(RHTI_DTYPE_ATOMIC_AND), num(RHTI_DTYPE_ATOMIC_OR),
               num(RHTI_DTYPE_ATOMIC_XOR), num(RHTI_DTYPE_ATOMIC_MAX), num(RHTI_DTYPE_ATOMIC_MIN),
               num(RHTI_DTYPE_SC_FAILURE)),
              (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15));

        check("fluxo",
              (TRACE_STREAM_BYTES, TRACE_STREAM_DATA_WIDTH, TRACE_STREAM_NONE.data'length,
               TRACE_STREAM_NONE.bytes'length),
              (4, 32, 32, 2));
        assert TRACE_STREAM_NONE.valid = '0' and sources(1).valid = '0'
            report "fluxo parado com valid"
            severity failure;
        assert TRACE_STREAM_NONE.last = '0' and unsigned(TRACE_STREAM_NONE.bytes) = 0
               and unsigned(TRACE_STREAM_NONE.data) = 0
            report "fluxo parado com valor"
            severity failure;
        check("envelope",
              (TRACE_ENCAP_LENGTH_WIDTH, TRACE_ENCAP_MAX_PAYLOAD, TRACE_ENCAP_FLOW_LSB, TRACE_ENCAP_FLOW_MSB,
               TRACE_ENCAP_EXTEND_BIT, num(TRACE_ENCAP_NULL_IDLE), num(TRACE_ENCAP_NULL_ALIGN),
               to_integer(unsigned'("" & TRACE_ENCAP_TYPE_INSTR)), to_integer(unsigned'("" & TRACE_ENCAP_TYPE_DATA))),
              (5, 31, 5, 6, 7, 0, 128, 0, 1));
        check("MSEO",
              (TRACE_MSEO_WIDTH, TRACE_MDO_WIDTH, num(TRACE_MSEO_NORMAL), num(TRACE_MSEO_END_FIELD),
               num(TRACE_MSEO_RESERVED), num(TRACE_MSEO_END_MESSAGE), num(TRACE_NTRACE_IDLE),
               TRACE_NTRACE_MAX_BYTES),
              (2, 6, 0, 1, 2, 3, 255, 38));
        check("ociosidade e sincronizacao",
              (num(trace_idle_byte(ETRACE)), num(trace_idle_byte(NTRACE)), trace_sync_nulls(0, 0),
               trace_sync_nulls(2, 1)),
              (0, 255, 31, 34));

        check("componentes",
              (num(TR_COMP_ENCODER), num(TR_COMP_FUNNEL), num(TR_COMP_RAM_SINK), num(TR_COMP_PIB_SINK),
               num(TR_COMP_ATB_BRIDGE), TR_COMPONENT_ADDR_WIDTH),
              (1, 8, 9, 10, 14, 12));
        check("tr_impl_value",
              (num(tr_impl_value(TR_COMP_ENCODER)), num(tr_impl_value(TR_COMP_RAM_SINK))),
              (16#101#, 16#901#));
        check("registradores comuns",
              (TR_CONTROL, TR_IMPL, TR_CONTROL_ACTIVE_BIT, TR_CONTROL_ENABLE_BIT, TR_CONTROL_EMPTY_BIT,
               TR_IMPL_VER_MAJOR_LSB, TR_IMPL_VER_MINOR_LSB, TR_IMPL_COMP_TYPE_LSB, TR_IMPL_PROTOCOL_MAJOR_LSB,
               TR_IMPL_PROTOCOL_MINOR_LSB),
              (0, 4, 0, 1, 3, 0, 4, 8, 16, 20));
        check("registradores do codificador",
              (TR_TE_CONTROL, TR_TE_IMPL, TR_TE_INST_FEATURES, TR_TE_INST_FILTERS, TR_TE_DATA_CONTROL,
               TR_TE_DATA_FILTERS, TR_TS_CONTROL, TR_TS_COUNTER_LOW, TR_TS_COUNTER_HIGH, TR_TE_TRIG_DBG,
               TR_TE_TRIG_EXT_IN, TR_TE_TRIG_EXT_OUT, TR_TE_FILTER_BASE, TR_TE_COMP_BASE, TR_TE_FILTER_STRIDE),
              (16#000#, 16#004#, 16#008#, 16#00C#, 16#010#, 16#01C#, 16#040#, 16#048#, 16#04C#, 16#050#, 16#054#,
               16#058#, 16#400#, 16#600#, 16#20#));
        check("trTeControl",
              (TR_TE_CONTROL_INST_TRACING_BIT, TR_TE_CONTROL_INST_MODE_LSB, TR_TE_CONTROL_INST_MODE_MSB,
               TR_TE_CONTROL_CONTEXT_BIT, TR_TE_CONTROL_INST_TRIG_ENABLE_BIT, TR_TE_CONTROL_STALL_OR_OVERFLOW_BIT,
               TR_TE_CONTROL_STALL_ENA_BIT, TR_TE_CONTROL_INHIBIT_SRC_BIT, TR_TE_CONTROL_SYNC_MODE_LSB,
               TR_TE_CONTROL_SYNC_MODE_MSB, TR_TE_CONTROL_SYNC_MAX_LSB, TR_TE_CONTROL_SYNC_MAX_MSB,
               TR_TE_CONTROL_FORMAT_LSB, TR_TE_CONTROL_FORMAT_MSB),
              (2, 4, 6, 9, 11, 12, 13, 15, 16, 17, 20, 23, 24, 26));
        check("trTeInstFeatures",
              (TR_TE_FEATURES_NO_ADDR_DIFF_BIT, TR_TE_FEATURES_NO_TRAP_ADDR_BIT,
               TR_TE_FEATURES_SEQUENTIAL_JUMP_BIT, TR_TE_FEATURES_IMPLICIT_RETURN_BIT,
               TR_TE_FEATURES_BRANCH_PREDICTION_BIT, TR_TE_FEATURES_JUMP_TARGET_CACHE_BIT,
               TR_TE_FEATURES_IMPLICIT_RETURN_LSB, TR_TE_FEATURES_IMPLICIT_RETURN_MSB,
               TR_TE_FEATURES_REPEATED_HISTORY_BIT, TR_TE_FEATURES_ALL_JUMPS_BIT,
               TR_TE_FEATURES_EXTEND_ADDR_MSB_BIT, TR_TE_FEATURES_SRC_ID_LSB, TR_TE_FEATURES_SRC_ID_MSB,
               TR_TE_FEATURES_SRC_BITS_LSB, TR_TE_FEATURES_SRC_BITS_MSB),
              (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 16, 27, 28, 31));
        check("trTeDataControl",
              (TR_TE_DATA_IMPLEMENTED_BIT, TR_TE_DATA_TRACING_BIT, TR_TE_DATA_TRIG_ENABLE_BIT,
               TR_TE_DATA_STALL_OR_OVERFLOW_BIT, TR_TE_DATA_STALL_ENA_BIT, TR_TE_DATA_DROP_BIT,
               TR_TE_DATA_DROP_ENA_BIT, TR_TE_DATA_NO_VALUE_BIT, TR_TE_DATA_NO_ADDR_BIT,
               TR_TE_DATA_ADDR_COMPRESS_LSB, TR_TE_DATA_ADDR_COMPRESS_MSB, num(TR_COMPRESS_NONE),
               num(TR_COMPRESS_XOR), num(TR_COMPRESS_DIFFERENTIAL)),
              (0, 1, 2, 3, 4, 5, 6, 16, 17, 18, 19, 0, 1, 2));
        check("trTsControl",
              (TR_TS_ACTIVE_BIT, TR_TS_COUNT_BIT, TR_TS_RESET_BIT, TR_TS_RUN_IN_DEBUG_BIT, TR_TS_MODE_LSB,
               TR_TS_MODE_MSB, TR_TS_PRESCALE_LSB, TR_TS_PRESCALE_MSB, TR_TS_ENABLE_BIT, TR_TS_WIDTH_LSB,
               TR_TS_WIDTH_MSB, num(TR_TS_MODE_NONE), num(TR_TS_MODE_EXTERNAL), num(TR_TS_MODE_SYSTEM),
               num(TR_TS_MODE_CORE), num(TR_TS_MODE_SHARED)),
              (0, 1, 2, 3, 4, 6, 8, 9, 15, 24, 29, 0, 1, 2, 3, 4));
        check("valores de campos",
              (num(TR_INST_MODE_OFF), num(TR_INST_MODE_BRANCH), num(TR_INST_MODE_HISTORY), num(TR_SYNC_OFF),
               num(TR_SYNC_PACKETS), num(TR_SYNC_CYCLES), num(TR_SYNC_HALFWORDS), num(TR_ACTION_TRACE_ON),
               num(TR_ACTION_TRACE_OFF), num(TR_ACTION_TRACE_NOTIFY), num(TR_NTRACE_PROTOCOL_MAJOR),
               num(TR_NTRACE_PROTOCOL_MINOR)),
              (0, 3, 6, 0, 1, 2, 3, 2, 3, 4, 1, 0));
        -- A posição no tipo do config_pkg é o valor do campo do registrador.
        check("ordem dos tipos",
              (dbg_trace_format_t'pos(ETRACE), dbg_trace_format_t'pos(NTRACE),
               dbg_trace_return_mode_t'pos(NONE), dbg_trace_return_mode_t'pos(COUNTER),
               dbg_trace_return_mode_t'pos(PARTIAL), dbg_trace_return_mode_t'pos(FULL)),
              (num(TR_FORMAT_ETRACE), num(TR_FORMAT_NTRACE), 0, 1, 2, 3));
        check("destino em RAM",
              (TR_RAM_CONTROL, TR_RAM_IMPL, TR_RAM_START_LOW, TR_RAM_START_HIGH, TR_RAM_LIMIT_LOW,
               TR_RAM_LIMIT_HIGH, TR_RAM_WP_LOW, TR_RAM_WP_HIGH, TR_RAM_RP_LOW, TR_RAM_RP_HIGH, TR_RAM_DATA,
               TR_RAM_CONTROL_MODE_BIT, TR_RAM_CONTROL_STOP_ON_WRAP_BIT, TR_RAM_CONTROL_MEM_FORMAT_LSB,
               TR_RAM_CONTROL_MEM_FORMAT_MSB, TR_RAM_CONTROL_ASYNC_FREQ_LSB, TR_RAM_CONTROL_ASYNC_FREQ_MSB,
               TR_RAM_IMPL_HAS_SRAM_BIT, TR_RAM_IMPL_HAS_SMEM_BIT, TR_RAM_WP_WRAP_BIT),
              (16#000#, 16#004#, 16#010#, 16#014#, 16#018#, 16#01C#, 16#020#, 16#024#, 16#028#, 16#02C#, 16#040#,
               4, 8, 9, 10, 12, 14, 12, 13, 0));
        check("funil e PIB",
              (TR_FUNNEL_CONTROL, TR_FUNNEL_IMPL, TR_FUNNEL_DIS_INPUT, TR_FUNNEL_MAX_INPUTS, TR_PIB_CONTROL,
               TR_PIB_IMPL, TR_PIB_CONTROL_MODE_LSB, TR_PIB_CONTROL_MODE_MSB, TR_PIB_CONTROL_CLK_CENTER_BIT,
               TR_PIB_CONTROL_CALIBRATE_BIT, TR_PIB_CONTROL_ASYNC_FREQ_LSB, TR_PIB_CONTROL_ASYNC_FREQ_MSB,
               TR_PIB_CONTROL_DIVIDER_LSB, TR_PIB_CONTROL_DIVIDER_MSB),
              (0, 4, 8, 16, 0, 4, 4, 7, 8, 9, 12, 14, 16, 31));
        check("modos do PIB e ponte ATB",
              (num(TR_PIB_MODE_OFF), num(TR_PIB_MODE_SWT_MANCHESTER), num(TR_PIB_MODE_SWT_UART),
               num(TR_PIB_MODE_PARALLEL_1), num(TR_PIB_MODE_PARALLEL_2), num(TR_PIB_MODE_PARALLEL_4),
               num(TR_PIB_MODE_PARALLEL_8), num(TR_PIB_MODE_PARALLEL_16), TR_ATB_CONTROL, TR_ATB_IMPL,
               TR_ATB_CONTROL_ID_LSB, TR_ATB_CONTROL_ID_MSB),
              (0, 4, 5, 8, 9, 10, 11, 12, 0, 4, 8, 14));

        o_ok <= '1';
        wait;

    end process proc_check;

end architecture rtl;
