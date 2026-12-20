import pathlib

def rep(t, old, new, name):
    assert old in t, f"Missing: {name}"
    return t.replace(old, new, 1)

# 1. term_config.h
p = pathlib.Path("src/term_config.h")
p.write_text(rep(p.read_text(),
    "gboolean crlfauto;           // line feed auto",
    "gint newline_rx;\n\tgint newline_tx;", "term_config.h"))

# 2. buffer.h
p = pathlib.Path("src/buffer.h")
p.write_text(rep(p.read_text(),
    "void put_chars(const char *, unsigned int, gboolean, gboolean);",
    "void put_chars(const char *, unsigned int, gint, gboolean);", "buffer.h"))

# 3. buffer.c
p = pathlib.Path("src/buffer.c")
t = p.read_text()
t = rep(t, "static int cr_received = 0;", "static int cr_received = 0;\nstatic int lf_received = 0;", "buf_var")
t = rep(t, "\tcr_received = 0;", "\tcr_received = 0;\n\tlf_received = 0;", "buf_clr")
s = t.index("void put_chars(")
e = t.index("\tif(buffer == NULL)")
new_put = '''void put_chars(const char *chars, unsigned int size, gint rx_mode, gboolean esc_clear_screen)
{
\tchar out_buffer[(BUFFER_RECEPTION*2) + TIMESTAMP_SIZE];
\tconst char *characters;
\tif(rx_mode != 0 || timestamp_on || esc_clear_screen)
\t{
\t\tint i, out_size = 0;
\t\tfor (i=0; i<size; i++)
\t\t{
\t\t\tgchar ch = chars[i];
\t\t\tif(esc_clear_screen && ch == '\\x1b') { clear_buffer(); cr_received = lf_received = 0; continue; }
\t\t\tif(need_to_write_timestamp && ch != '\\r' && ch != '\\n') { out_size += insert_timestamp(&out_buffer[out_size]); need_to_write_timestamp = 0; }
\t\t\tif(rx_mode == 0) { if(ch == '\\n') need_to_write_timestamp = 1; out_buffer[out_size++] = ch; }
\t\t\telse if(ch == '\\r') {
\t\t\t\tif(lf_received && rx_mode != 4) { lf_received = 0; continue; }
\t\t\t\tcr_received = 1; lf_received = 0; need_to_write_timestamp = 1;
\t\t\t\tif(rx_mode == 1) out_buffer[out_size++] = '\\r';
\t\t\t\telse if(rx_mode == 2) out_buffer[out_size++] = '\\n';
\t\t\t\telse if(rx_mode == 3) { out_buffer[out_size++] = '\\r'; out_buffer[out_size++] = '\\n'; }
\t\t\t\telse if(rx_mode == 4) { out_buffer[out_size++] = '\\n'; out_buffer[out_size++] = '\\r'; }
\t\t\t} else if(ch == '\\n') {
\t\t\t\tif(cr_received) { cr_received = 0; continue; }
\t\t\t\tlf_received = 1; cr_received = 0; need_to_write_timestamp = 1;
\t\t\t\tif(rx_mode == 1) out_buffer[out_size++] = '\\r';
\t\t\t\telse if(rx_mode == 2) out_buffer[out_size++] = '\\n';
\t\t\t\telse if(rx_mode == 3) { out_buffer[out_size++] = '\\r'; out_buffer[out_size++] = '\\n'; }
\t\t\t\telse if(rx_mode == 4) { out_buffer[out_size++] = '\\n'; out_buffer[out_size++] = '\\r'; }
\t\t\t} else { cr_received = lf_received = 0; out_buffer[out_size++] = ch; }
\t\t}
\t\tchars = out_buffer;
\t\tsize = out_size;
\t}
'''
p.write_text(t[:s] + new_put + t[e:])

# 4. serial.h & serial.c
p = pathlib.Path("src/serial.h")
p.write_text(rep(p.read_text(), "void configure_crlfauto(gboolean);",
    "void configure_newline_rx(gint);\nvoid configure_newline_tx(gint);", "serial.h"))

p = pathlib.Path("src/serial.c")
t = p.read_text()
t = rep(t, "put_chars(c, bytes_read, config.crlfauto, config.esc_clear_screen);",
    "put_chars(c, bytes_read, config.newline_rx, config.esc_clear_screen);", "serial_call")
t = rep(t, "void configure_crlfauto(gboolean crlfauto)\n{\n\tconfig.crlfauto = crlfauto;\n}",
    "void configure_newline_rx(gint m) { config.newline_rx = m; }\nvoid configure_newline_tx(gint m) { config.newline_tx = m; }", "serial_fn")
p.write_text(t)

# 5. interface.h & interface.c
p = pathlib.Path("src/interface.h")
p.write_text(rep(p.read_text(), "void Set_crlfauto(gboolean crlfauto);",
    "void Set_newline_rx(gint mode);\nvoid Set_newline_tx(gint mode);", "interface.h"))

p = pathlib.Path("src/interface.c")
t = p.read_text()
t = rep(t, "gboolean crlfauto_on;", "gint newline_rx_mode = 3;\ngint newline_tx_mode = 2;", "if_glob")
t = rep(t, "void CR_LF_auto_toggled_callback(GtkAction *action, gpointer data);",
    "void newline_rx_radio_callback(GtkAction *action, gpointer data);\nvoid newline_tx_radio_callback(GtkAction *action, gpointer data);", "if_proto")
t = rep(t, '{"Configuration", NULL, N_("_Configuration")},',
    '{"Configuration", NULL, N_("_Configuration")},\n\t{"NewlineRXMenu", NULL, N_("Newline _RX")},\n\t{"NewlineTXMenu", NULL, N_("Newline _TX")},', "if_menu")
t = rep(t, '\t{"CRLFauto", NULL, N_("_CR LF auto"), NULL, NULL, G_CALLBACK(CR_LF_auto_toggled_callback), FALSE},\n', "", "if_tog")
t = rep(t, "const GtkRadioActionEntry menu_view_radio_entries[] =",
    'const GtkRadioActionEntry menu_newline_rx_radio_entries[] = {\n'
    '\t{"NewlineRxRaw", NULL, N_("Raw (As received)"), NULL, NULL, 0},\n'
    '\t{"NewlineRxCR", NULL, N_("CR (Normalize to CR)"), NULL, NULL, 1},\n'
    '\t{"NewlineRxLF", NULL, N_("LF (Normalize to LF)"), NULL, NULL, 2},\n'
    '\t{"NewlineRxCRLF", NULL, N_("CR+LF (Normalize)"), NULL, NULL, 3},\n'
    '\t{"NewlineRxLFCR", NULL, N_("LF+CR (Normalize)"), NULL, NULL, 4}\n};\n'
    'const GtkRadioActionEntry menu_newline_tx_radio_entries[] = {\n'
    '\t{"NewlineTxCR", NULL, N_("CR (0x0D)"), NULL, NULL, 0},\n'
    '\t{"NewlineTxLF", NULL, N_("LF (0x0A)"), NULL, NULL, 1},\n'
    '\t{"NewlineTxCRLF", NULL, N_("CR+LF (0x0D 0x0A)"), NULL, NULL, 2},\n'
    '\t{"NewlineTxLFCR", NULL, N_("LF+CR (0x0A 0x0D)"), NULL, NULL, 3}\n};\n'
    'const GtkRadioActionEntry menu_view_radio_entries[] =', "if_rad")
t = rep(t, '"      <menuitem action=\'CRLFauto\'/>"',
    '"      <menu action=\'NewlineRXMenu\'>"\n'
    '"        <menuitem action=\'NewlineRxRaw\'/><menuitem action=\'NewlineRxCR\'/>"\n'
    '"        <menuitem action=\'NewlineRxLF\'/><menuitem action=\'NewlineRxCRLF\'/><menuitem action=\'NewlineRxLFCR\'/>"\n'
    '"      </menu>"\n'
    '"      <menu action=\'NewlineTXMenu\'>"\n'
    '"        <menuitem action=\'NewlineTxCR\'/><menuitem action=\'NewlineTxLF\'/>"\n'
    '"        <menuitem action=\'NewlineTxCRLF\'/><menuitem action=\'NewlineTxLFCR\'/>"\n'
    '"      </menu>"', "if_xml")

s = t.index("void Set_crlfauto(")
e = t.index("void Set_autoreconnect_enabled(")
new_set = '''void Set_newline_rx(gint mode)
{
\tconst gchar *n[] = {"NewlineRxRaw","NewlineRxCR","NewlineRxLF","NewlineRxCRLF","NewlineRxLFCR"};
\tif(mode < 0 || mode > 4) mode = 3;
\tnewline_rx_mode = mode;
\tGtkAction *a = gtk_action_group_get_action(action_group, n[mode]);
\tif(a) gtk_radio_action_set_current_value(GTK_RADIO_ACTION(a), mode);
}
void Set_newline_tx(gint mode)
{
\tconst gchar *n[] = {"NewlineTxCR","NewlineTxLF","NewlineTxCRLF","NewlineTxLFCR"};
\tif(mode < 0 || mode > 3) mode = 2;
\tnewline_tx_mode = mode;
\tGtkAction *a = gtk_action_group_get_action(action_group, n[mode]);
\tif(a) gtk_radio_action_set_current_value(GTK_RADIO_ACTION(a), mode);
}
'''
t = t[:s] + new_set + t[e:]

t = rep(t, "void CR_LF_auto_toggled_callback(GtkAction *action, gpointer data)\n{\n\tcrlfauto_on = gtk_toggle_action_get_active(GTK_TOGGLE_ACTION(action));\n\tconfigure_crlfauto(crlfauto_on);\n}",
    "void newline_rx_radio_callback(GtkAction *a, gpointer d) { newline_rx_mode = gtk_radio_action_get_current_value(GTK_RADIO_ACTION(a)); configure_newline_rx(newline_rx_mode); }\n"
    "void newline_tx_radio_callback(GtkAction *a, gpointer d) { newline_tx_mode = gtk_radio_action_get_current_value(GTK_RADIO_ACTION(a)); configure_newline_tx(newline_tx_mode); }", "if_cb")
t = rep(t, "gtk_action_group_add_radio_actions(action_group, menu_view_radio_entries,",
    "gtk_action_group_add_radio_actions(action_group, menu_newline_rx_radio_entries, 5, 3, G_CALLBACK(newline_rx_radio_callback), Fenetre);\n\t"
    "gtk_action_group_add_radio_actions(action_group, menu_newline_tx_radio_entries, 4, 2, G_CALLBACK(newline_tx_radio_callback), Fenetre);\n\t"
    "gtk_action_group_add_radio_actions(action_group, menu_view_radio_entries,", "if_add")
t = rep(t, "put_chars(string, bytes_written, crlfauto_on, esc_clear_screen_on);",
    "put_chars(string, bytes_written, newline_rx_mode, esc_clear_screen_on);", "if_echo")
t = rep(t, "static void Got_Input(VteTerminal *widget, gchar *text, guint length, gpointer ptr)\n{\n\tsend_serial(text, length);\n}",
    "static void Got_Input(VteTerminal *w, gchar *txt, guint len, gpointer p)\n{\n"
    "\tif(len == 1 && txt[0] == '\\r') {\n"
    "\t\tif(newline_tx_mode == 0) send_serial(\"\\r\", 1);\n"
    "\t\telse if(newline_tx_mode == 1) send_serial(\"\\n\", 1);\n"
    "\t\telse if(newline_tx_mode == 2) send_serial(\"\\r\\n\", 2);\n"
    "\t\telse if(newline_tx_mode == 3) send_serial(\"\\n\\r\", 2);\n"
    "\t\treturn;\n\t}\n\tsend_serial(txt, len);\n}", "if_in")
p.write_text(t)

# 6. term_config.c
p = pathlib.Path("src/term_config.c")
t = p.read_text()
t = rep(t, "gint *crlfauto;", "gint *crlfauto;\ngint *newline_rx;\ngint *newline_tx;", "tc_glob")
t = rep(t, '{"crlfauto", CFG_BOOL, &crlfauto},',
    '{"crlfauto", CFG_BOOL, &crlfauto},\n\t{"newline_rx", CFG_INT, &newline_rx},\n\t{"newline_tx", CFG_INT, &newline_tx},', "tc_cfg")
t = rep(t, "Set_crlfauto(config.crlfauto);", "Set_newline_rx(config.newline_rx);\n\tSet_newline_tx(config.newline_tx);", "tc_flg")
t = rep(t, "if(crlfauto[i] != -1)\n\t\t\t\t\tconfig.crlfauto = (gboolean)crlfauto[i];\n\t\t\t\telse\n\t\t\t\t\tconfig.crlfauto = FALSE;",
    "if(crlfauto[i] != -1) config.newline_rx = crlfauto[i] ? 3 : 0;\n"
    "\t\t\t\tif(newline_rx && newline_rx[i] >= 0 && newline_rx[i] <= 4) config.newline_rx = newline_rx[i];\n"
    "\t\t\t\tif(newline_tx && newline_tx[i] >= 0 && newline_tx[i] <= 3) config.newline_tx = newline_tx[i];", "tc_ld")
t = rep(t, "config.crlfauto = FALSE;", "config.newline_rx = 3;\n\tconfig.newline_tx = 2;", "tc_def")
s = t.index("if(config.crlfauto == FALSE)")
e = t.index("if(config.autoreconnect_enabled == FALSE)")
t = t[:s] + 'string = g_strdup_printf("%d", config.newline_rx);\n\tcfgStoreValue(cfg, "newline_rx", string, CFG_INI, pos);\n\tg_free(string);\n' \
            '\tstring = g_strdup_printf("%d", config.newline_tx);\n\tcfgStoreValue(cfg, "newline_tx", string, CFG_INI, pos);\n\tg_free(string);\n\n\t' + t[e:]
p.write_text(t)
print("PATCH OK")
