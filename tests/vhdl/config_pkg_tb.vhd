-- =============================================================================
-- Invólucro de teste do config_pkg
--
-- Expõe como portas as larguras e as constantes derivadas do config_pkg da
-- lista de fontes (a padrão, ou uma variante gerada que a substitui), para
-- que o cocotb e as provas formais as conferam: XLEN, REG_BITS, NUM_REGS,
-- ADDR_BITS, o comprimento de cada subtipo, as constantes compostas, o mapa
-- de memória e o nome da ISA. A chamada de check_isa fica no generate, de
-- modo que uma configuração inválida falha na elaboração. Uma asserção
-- confere que cada nome anterior (IS_64, IS_E, HAS_*, FLASH_* e RAM_*) vale o
-- mesmo que o atual.
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use work.utils_pkg.all;
use work.config_pkg.all;

entity config_pkg_tb is
    port (
        -- Valor de XLEN.
        o_xlen            : out   std_logic_vector(7 downto 0);
        -- Valor de REG_BITS.
        o_reg_bits        : out   std_logic_vector(7 downto 0);
        -- Valor de NUM_REGS.
        o_num_regs        : out   std_logic_vector(7 downto 0);
        -- Valor de ADDR_BITS.
        o_addr_bits       : out   std_logic_vector(7 downto 0);
        -- Comprimento de word_st.
        o_word_len        : out   std_logic_vector(7 downto 0);
        -- Comprimento de reg_st.
        o_reg_len         : out   std_logic_vector(7 downto 0);
        -- Comprimento de addr_st.
        o_addr_len        : out   std_logic_vector(7 downto 0);
        -- Comprimento de map_addr_st.
        o_map_len         : out   std_logic_vector(7 downto 0);
        -- Valor de RV64.
        o_rv64            : out   std_logic;
        -- Valor de RVE.
        o_rve             : out   std_logic;
        -- Valor de HAS_MULTIPLICATION.
        o_has_multiplication : out  std_logic;
        -- Valor de CAP_COUNTERS.
        o_cap_counters    : out   std_logic;
        -- Valor de HAS_SSCOF.
        o_has_sscof       : out   std_logic;
        -- Vale '1' quando check_isa aceitou a configuração.
        o_isa_ok          : out   std_logic;
        -- Vale '1' quando há cache de instruções.
        o_mem_l1i         : out   std_logic;
        -- Vale '1' quando a memória de instruções é alcançada pelo barramento.
        o_instr_on_bus    : out   std_logic;
        -- Vale '1' quando a memória de dados é alcançada pelo barramento.
        o_data_on_bus     : out   std_logic;
        -- Vale '1' quando há cache de dados.
        o_mem_l1d         : out   std_logic;
        -- Fim exclusivo da BOOT_MEMORY em bytes.
        o_boot_end        : out   std_logic_vector(ADDR_BITS downto 0);
        -- Base da memória de instruções em bytes.
        o_instr_base      : out   std_logic_vector(ADDR_BITS downto 0);
        -- Fim exclusivo da memória de instruções em bytes.
        o_instr_end       : out   std_logic_vector(ADDR_BITS downto 0);
        -- Base da memória de dados em bytes.
        o_data_base       : out   std_logic_vector(ADDR_BITS downto 0);
        -- Fim exclusivo da memória de dados em bytes.
        o_data_end        : out   std_logic_vector(ADDR_BITS downto 0);
        -- Nome da ISA (isa_string) nos 16 primeiros caracteres, ASCII, completado com espaços.
        o_isa             : out   std_logic_vector(127 downto 0)
    );
end entity config_pkg_tb;

architecture rtl of config_pkg_tb is

    -- Número de caracteres de o_isa.
    constant ISA_CHARS : natural := 16;

    -- Codifica os primeiros ISA_CHARS caracteres de isa_string em ASCII, completando com espaços.

    function isa_bits return std_logic_vector is

        -- Texto da ISA.
        constant TEXT    : string := isa_string;
        -- Resultado codificado.
        variable result  : std_logic_vector((ISA_CHARS * 8 - 1) downto 0);
        -- Caractere lido, com espaço depois do fim do texto.
        variable char    : character;
        -- Posição do bit menos significativo do caractere i dentro do resultado.
        variable low_bit : natural;

    begin

        for i in 0 to (ISA_CHARS - 1) loop

            if i < TEXT'length then
                char := TEXT(TEXT'left + i);
            else
                char := ' ';
            end if;

            low_bit                              := (ISA_CHARS - 1 - i) * 8;
            result((low_bit + 7) downto low_bit) := std_logic_vector(to_unsigned(character'pos(char), 8));

        end loop;

        return result;

    end function isa_bits;

begin

    o_xlen      <= std_logic_vector(to_unsigned(XLEN, 8));
    o_reg_bits  <= std_logic_vector(to_unsigned(REG_BITS, 8));
    o_num_regs  <= std_logic_vector(to_unsigned(NUM_REGS, 8));
    o_addr_bits <= std_logic_vector(to_unsigned(ADDR_BITS, 8));
    o_word_len  <= std_logic_vector(to_unsigned(word_st'length, 8));
    o_reg_len   <= std_logic_vector(to_unsigned(reg_st'length, 8));
    o_addr_len  <= std_logic_vector(to_unsigned(addr_st'length, 8));
    o_map_len   <= std_logic_vector(to_unsigned(map_addr_st'length, 8));

    o_rv64               <= to_sl(RV64);
    o_rve                <= to_sl(RVE);
    o_has_multiplication <= to_sl(HAS_MULTIPLICATION);
    o_cap_counters       <= to_sl(CAP_COUNTERS);
    o_has_sscof          <= to_sl(HAS_SSCOF);

    o_mem_l1i      <= to_sl(MEM_L1I);
    o_instr_on_bus <= to_sl(INSTR_ON_BUS);
    o_data_on_bus  <= to_sl(DATA_ON_BUS);
    o_mem_l1d      <= to_sl(MEM_L1D);

    assert IS_64 = RV64 and IS_E = RVE and HAS_ICACHE = MEM_L1I and HAS_DCACHE = MEM_L1D
        and HAS_ZICCLSM = ISA_ZICCLSM and HAS_ZIFENCEI = ISA_ZIFENCEI and HAS_ZIMOP = ISA_ZIMOP
        and HAS_ZICOND = ISA_ZICOND and HAS_ZMMUL = ISA_ZMMUL and HAS_M = ISA_M
        and HAS_ZICSR = ISA_ZICSR and HAS_INTERRUPTS = PRIV_M_INTERRUPTS
        and HAS_ACCESS_FAULTS = PRIV_ACCESS_FAULTS and HAS_ZICNTR = ISA_ZICNTR
        and HAS_ZIHPM = ISA_ZIHPM and HAS_SSCOFPMF = ISA_SSCOFPMF
        and HAS_ZIHINTNTL = ISA_ZIHINTNTL and HAS_ZIHINTPAUSE = ISA_ZIHINTPAUSE
        and HAS_ANY_COUNTER = CAP_COUNTERS
        and FLASH_ON_BUS = INSTR_ON_BUS and RAM_ON_BUS = DATA_ON_BUS and FLASH_BASE = INSTR_BASE
        and FLASH_END = INSTR_END and RAM_BASE = DATA_BASE and RAM_END = DATA_END
        report "Um nome anterior diverge do atual"
        severity failure;

    o_boot_end   <= std_logic_vector(BOOT_MEMORY_END);
    o_instr_base <= std_logic_vector(INSTR_BASE);
    o_instr_end  <= std_logic_vector(INSTR_END);
    o_data_base  <= std_logic_vector(DATA_BASE);
    o_data_end   <= std_logic_vector(DATA_END);

    o_isa <= isa_bits;

    gen_check : if check_isa generate
        o_isa_ok <= '1';
    end generate gen_check;

end architecture rtl;
