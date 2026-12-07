"""Writing the output workbook.

    output.py           write_output(): the table of contents, one create_<name>_sheet per tab
    schedule_sheet.py   the tab "Schedule": create_schedule_sheet() and its helpers
    individual_schedules_sheet.py
                        the tab "Individual schedules": create_individual_schedules_sheet()
                        and its helpers
    full_overview_sheet.py
                        the tab "Full overview": create_full_overview_sheet() and its helpers
    colours.py          post_colours(), team_colours(): the colours of posts and teams on
                        every output tab (their own colour, else one from PALETTE);
                        fill(): a colour as the fill of a cell
    layout.py           column_width(): layout helpers shared by the output tabs
"""
