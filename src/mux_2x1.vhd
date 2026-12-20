-- =============================================================================
-- Multiplexador 2x1 parametrizável
--
-- Seleciona combinacionalmente entre dois barramentos de entrada de largura
-- configurável (data_width) de acordo com o sinal seletor i_sel.
--
-- Quando i_sel = '0': o_d = i_d0
-- Quando i_sel = '1': o_d = i_d1
-- =============================================================================

library ieee;
use ieee.std_logic_1164.all;

entity mux_2x1 is
    generic (
        -- Largura dos barramentos de dados (em bits).
        data_width : natural := 8
    );
    port (
        -- Entrada de dados 0 (selecionada quando i_sel = '0').
        i_d0  : in    std_logic_vector((data_width - 1) downto 0);
        -- Entrada de dados 1 (selecionada quando i_sel = '1').
        i_d1  : in    std_logic_vector((data_width - 1) downto 0);
        -- Sinal seletor do multiplexador.
        i_sel : in    std_logic;
        -- Saída de dados selecionada.
        o_d   : out   std_logic_vector((data_width - 1) downto 0)
    );
end entity mux_2x1;

architecture rtl of mux_2x1 is

begin

    assert data_width >= 1
        report "mux_2x1: data_width deve ser no mínimo 1"
        severity failure;

    o_d <= i_d1 when (i_sel = '1') else
           i_d0;

end architecture rtl;
