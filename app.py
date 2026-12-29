import os
from datetime import date, datetime, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from auth import (
    PERMISOS_POR_DEFECTO,
    SECCIONES_PORTAL,
    actualizar_estado_usuario,
    actualizar_permisos_usuario,
    autenticar_usuario,
    cambiar_password_usuario,
    crear_usuario,
    editar_usuario,
    eliminar_usuario,
    generar_username_sugerido,
    listar_historial_accesos,
    listar_usuarios,
    obtener_usuario_por_id,
    registrar_acceso_portal,
)
import importlib
import database as _db_mod
importlib.reload(_db_mod)
get_connection = _db_mod.get_connection
init_db = _db_mod.init_db
from hardware_service import procesar_marcaje_hardware
from logic import (
    COBERTURAS_SERVICIO,
    PERFILES_DEDUCCIONES_LEGALES,
    calcular_deducciones_legales_empleado,
    calcular_horas_y_costes,
    calcular_minutos_esperados_turno,
    calcular_tardanza_entrada,
    clasificar_tipo_turno,
    esquema_franjas_servicio,
    generar_acta_herramientas_pdf_bytes,
    generar_comprobante_pago_pdf_bytes,
    generar_factura_pdf_bytes,
    generar_reporte_excel_bytes,
    generar_reporte_pdf_bytes,
    guardar_acta_firmada,
    guardar_selfie,
    turno_aplica_en_fecha,
    validar_geocerca,
    verificar_alertas_ausencia_automaticas,
)
from notifications import construir_url_whatsapp_directo, enviar_notificacion_telegram, enviar_notificacion_whatsapp
from turnover_ml import FEATURE_COLUMNS, predecir_riesgo_plantilla

try:
    from streamlit_js_eval import get_geolocation
    HAS_JS_EVAL = True
except ImportError:
    HAS_JS_EVAL = False

st.set_page_config(
    page_title="SERVIP SECURITY | Portal Operativo",
    page_icon="🛡️",
    layout="wide",
)

LOGO_SERVIP_DATA_URI = (
    "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAMCAgMCAgMDAwMEAwMEBQgFBQQEBQoHBwY"
    "IDAoMDAsKCwsNDhIQDQ4RDgsLEBYQERMUFRUVDA8XGBYUGBIUFRT/2wBDAQMEBAUEBQkFBQkUDQsNFBQUFBQUFBQUF"
    "BQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBQUFBT/wAARCADcANwDASIAAhEBAxEB/8QAHgAAAgI"
    "CAwEBAAAAAAAAAAAAAAgHCQUGAQQKAgP/xABKEAABAwMCAwQHBQQIAwcFAAABAgMEBQYRAAcIEiETMUFRFCIyQmFxg"
    "QkVYpGhI1JyghYzQ1OSorGyJHPBF0RFY5PC0SU0VIPw/8QAHAEBAAIDAQEBAAAAAAAAAAAAAAMEAgUGAQcI/8QAOxE"
    "AAQIDBQQJAgYCAQUAAAAAAQACAwQRBRIhMUFRYXGBBhMiMpGhwdHwFLEHIzNCUuGCwnJikqKy8f/aAAwDAQACEQMRA"
    "D8As90aNGiI0aNGiI0aNGiI0aNcjqcDqfhoi40ajbcXiGsjbRTkeo1VMypo/wDDqcA88D5KweVH8xGl2uzjTu24vSG"
    "7SokejREZ5pkgekuoHmpRw2j65+esHvbDF55oN69AJNAnSPRJUeiR3q8BrVq7upZtsqUmqXTSISx3ocmIKv8ACCTqr"
    "ncrilp8h5xN37oLqr4JzBpz652D5crOGk/Lm1CtW4vLQghQpVt1mqL8HJclmGk/HlSlw/rqt9U136bS7gMPE0Hmpeq"
    "cO8QPnirfZ/FdtfBJAuQyiP8A8WG84Pz5QNYpXGZtoFYEuqqHmKcr/qdU5P8AGLWJ0lDFKsmj9q6oIbQ87KkrUT0AA"
    "Dick/Aa7t1b+7t2ZFZl17b2nUKM+cNOz6JIaSs9+ApbnU48NRumnNcGFlCcgXNBPAVKyEGoLgagbj7K4WPxjbYvnC6"
    "lUI/xdpzmP0zrYaXxJ7Z1dQS1eEFlR92WFsf70gapMt/ih3CuFL7kCxaPWGo/L2yoVNlK7POccxbd9XOD3+Wsoni8d"
    "p7qWa9t96Ks9T6JPejq+iXkrGshMvvXerNdxafUFedVhW9hz9le1SLipVwNByl1OFUkH3okhDv+0nWQPQ4PQ+WqQ7b"
    "4qLAmvoWqTXLXkjr2z0cPISf+YwoL/wAmmW2v4q7wCG/6KX3FvGKgZ9CW+mYsJ+LTnK8n6DWX1cIfqVbxBHnl5rzqn"
    "ZjHhj/asm0aV+xeOGlTXURLvoj1HfB5VS4GXWgfxNq9dP05tMTa930W9aYmoUKqRarDPe7FcCuU+Sh3pPwIGrYIIqF"
    "Csvo0aNeojRo0aIjRo0aIjRo0aIjRo0aIjRo0aIjRo0vm/XFRCsJx6gWt2NWuXPZuve2xDV3YIH9Y5+AdAe/y14TTE"
    "opR3L3ctnaimCVXpwbfcTliCwOeQ/8Awo8vxHAHnpL94OK+5rzp018VBmx7ObJQ68qR2XMP3XH+9Sj/AHbYz8Dpad8"
    "eIun2XU5r9alrvC+XlZcgOPkojq8PSnE9xHgyjr5lHdqL6HszuJxCU+n7iX7UnYFgpfQkvRuTMaIV8i3Y0ZPqoaQcc"
    "yjg4BV63KdaWctKFLQ+te8MYTQOOp0DRm4nTyqr0CVfFddAJOwabydPmSyV28U9OanfdVhUN66Ko8rs251QYWGlrP8"
    "AdRU+u4fIuEZ/c1C+8Ve3KkXBHpe5UmrU9a22pKabJR2LbTK+qVIjpwgdM9MA9MHUp8TW0SuEreG07jsv0hqkKDUyA"
    "6+8XFJkskB1Cl+PMOVXycIHQamHjmtSn7x7J2lu9bzXaIjMtmQUDJ9Ee7gr4tu5SfLmOuYFvS5mJGMxt6DM1AiHvNf"
    "o2mQriMNeC2hkIghx2E0fDoboyI27Ss3QOBHZ23WKCxXqxW69Kr6uxgP9qIzLiyyXgEhtJ5SUJURzKOcY0lvEfs8dj"
    "N2KtazchyXAbDcmDIdAC3GHE5RzY6cw6pOOmUnVhHDrfNHvPhTti5K/HeqS7MSp51McFbzb0IK5FpAI5ldkpJwTg5O"
    "dIRxS75Mb/boOXFDp7lNpzERuDEafUC6ptBUrnXjoCSs9BnAwMnXPdEpu2o1sTMGbiOfDh3muLqUDg7s3QKUq3PDfs"
    "WwtaDJMk4b4TQ1zqEUzpTGvNbDwKSqRE4lbYVVi0jmRIREU9jlEktKDWM+9nIHxI023G/fdTtrau6LeuK2pdZpFcfH"
    "3TW4nZiPBUOzU22+D6wcSpDmFe8FYB6EaRXhwsSjbmbw0C2a5VZVGiT1rQ3LhLSl1LwQVNBJUCASoAeeSMddWW7oUS"
    "RQ+Gvcek3pOXVafCp8hmDU6ipBflNBpBYW8UgDtg9lIOMnlSe85NTpYZeW6SSUy/tu7AuYggX8HMI1BzbszwOE1k9Z"
    "Es6NCbgMceWII4ZFQl9mTBdh2HuFVmG1LfcmsMNpScc5QytYTn4lY/PS8cXV/7h7jX5b9Pv61GbXrkKH2UeFHUVdsh"
    "1wlK+qld5GOh8NNDwK0etROEy55NBRivT5k9UBRISO3SwhDZ5j0GFjx6dNQHbtlbg3nxl2VRt13PSbiacjyXypbKsx"
    "mUqeQD2Xq9eQ/Hr11JZ0eDD6R2raMW4TCBzJ6wBrADdGV3QnbReTEN7rPlZdte3T/AI4nXfsTO29wgbQW1R7Ysqu2w"
    "usXLVYTz79SDriXgtltCnl8yVDs0hS0oSAD1Iz46QPeDbM7b76VyzKDJkT1QqkmLBcB/bK5+UtpyMeuOcJJGOo06HF"
    "jt3uTu9uTJqthzU0+PZcFEd50VBUN5TzyTIdKFdAQlHZZyoeGob4ENu6hu7vrLvevuvVRqhn016VKUXFSJq8hnmUe8"
    "jCl/wAo0sCfjyNnRranJzrR1d50Mmt17jVuvZq0gABLQgMjzDJKDBu9qgdTMDPjQrp3Hc29vDhUo1LvunC5KUptS2V"
    "VBfpSS2kpCy3KQe0RylSQeY4GRkalbZviVolaq0eTa9flWddHQJp86QGi6f3W3xht0fgWEk+R0wNOummJb3C3YrfI5"
    "b8OO7S6cHAClyDGUe1UAeh7eRzAeYbRqt3afaCv8Um6VWYpKItIbeL1RmSQxyxYSVElKOVA6ZUQhKR8T4HW6sG3TNw"
    "I8aaaIPUht9w7hcRUi6dW4A0Na5KjP2eIMRjIRv3yaA502136aK4fanjMSuQijbhxPu2UkhH3qy0UoB/85rvR/Enp8"
    "BpooU6NUobMuJIalRXkhbT7KwtC0nuIUOhGqH/6c7jcM1bjWnufRpFYoCRyxJBc5nENg+1EknotIznsl5A7sIPXTd7"
    "AcS02yobVXtWqt3PZj7oEiAtRSGln3VIOTHe/RX4h113stPQ4zWuqCHd1wNWu4HbuPKtFz8WA6GSKHDMHMcfdWV6Na"
    "rtzuZQd06Aiq0KWHkDCX46/VejLPuOJ8D5HuPgdbVrZqsjRo0aIjRo0aIjRo0aIjXPfrjS8cVG/yrFgG0rekEXJPbH"
    "bvtdVw2ldwTj+0X4DvA695GmSLA8SnEo/FlvWTZD6nKmtRYnVKMcqaJ6Flk/vfvL93qB1yRWtujvhPerYsXa9L1Zua"
    "YsxZFXpwLq0rPRTMQjx7wp/58pAyo8b5bpVJ2rnbGxQ9ULmqLnoNTkwjzrC1HBhMkeP96v5pzgKJiu7LGv/AINN0qB"
    "PclxWawhlM6LIhPBxp1BHK42tPQ8vVSFAjBGSCR11o48y2M7qWuF9wJYwml+mp1u1p91fhwnMF8g0BoSNK+qnOkfZr"
    "1OfZzzlSvKNFvdTIkClNth1hoqzypdc5ubqQRzgcoOfaxnWA4P99Jmx1+1La2/UGLQJstcNxub1RT5meRXNnp2Tnsq"
    "8OoV3Zy4Wz192nxA0uj7l0dl1i46bGdgy4MZ4JdSVJyqK6DgONlQC2yrAzg5HrDUI8RfDVb/EBZUvcnbqI6xdwddcq"
    "NNd5kuynEHDzDraiezkNkHoMBWMeKTr4rLW9FtCJHsjpJW48htbob1USpoKg93AFrjXfhUrtYkgyXYybs3MY0rW83X"
    "ntCk7iJ2Sc3B2KrdoNNqlVOgJ+8aA8r1lrbbB5Wc+Kgjma+OGz46g/gW3MoVz7S3ptfek6NEpUeO7IbcnvJaQIj3qP"
    "J5lEAciylY/j+Gtb2y+0JrNkbRRrbl0R24bxgqESBNkOfslM4w32oHrrWj2QBjmAGTkddBtnher151STcN8yGrRZnv"
    "KlmmR44VNXzq5zysZCWE9enaEEDuSdbyzej079DM2Xaput6wOhObi68MS5rRkDnuqVSmrRgmPDmpUVN2jgcBTYSspw"
    "98T1L4aqbflqz4C7ypkuYfQlwX0tx3sBbTiipQPqLRyEYBPTUL2/ste19LXJoNpVNyAtRU2842W2UpJ6DtXOVJwPHO"
    "nt2c4b2HJKGtvbCM+Wg4VV5bYlvJPmX3AG2z/AABOmht3gZuqvqbkXXc0eAT3sshUx1I8uZRCR9M6+kysh1EeLNQGB"
    "j4tLxcSSS0UHZBoORXMxZjrGMhvNQ2tANK7zj5Kq6k8IV78zT0mqUCjOpIUO0qfaOIPyZSvBHz1vFc4fL/u2ntQa/u"
    "23VojRBRGlvT5DSSO4gKRj66tno3AtYUFCfT51ZqbniVSUspP0QkH9dbEzwd7WNIwaA86f3lz3yf92ti6WfEcHvfiM"
    "uy3DhUE+ariMGgta3A7z7hU7UPYjdCyIgjWtuyxT46VFaY0adOit8x7zy9ny5+OsQ9tpvtQdyIl/RZKLpueGtDqajF"
    "qLMx1YSnkCVIUQtSSn1SOXqDq5ebwYbYS0kN0ydEJ95ioO5H+Ika0m5OAW35SFqoly1CCv3UTmW5KM/Mcp1A+QqXOq"
    "0lwINWA1BzBpQkFSCZIAGOGVCfWqrE3g44tzp9l1C0atZ0azqjUGFRpcxTL7TymyMLDaHOiSodM5PQ9NSbwJ3Rb9R2"
    "Er9lUavQ7ev2U/JUpUogOHtEJQ282nIK+RORgHII69Dpjb84Rdxrcp7zAhQ70ouPWjNBMhJHxjvD/AG5Ok+v7hctOt"
    "y30xIsmw662o8yWULXGSv8AGws87fzQrp+7rkp3oxKus90hAhdU0uD6sF7tDK804kbhVbWBakUTAjxHXzQihwwOwjD"
    "mtq46L6h0GzbS2Rsz/iZDpYRIhRFBbiWm8Ijsqx761+sR3+qD46nDYfZA7EbQf0XpM6nRNwKvGclPy5XrgyQkDISPW"
    "W2yFgYHTPU+1pELNptwcJe69JvC57ZZuilNLUhifHfK46lKGO0ad7kvJGcJcAPXuHQhwrF4i7Mn2pem9VTqbD8+Okw"
    "YdD7Uek0+Klf7CPy/3j7nrrWnI9kZwjXAW/ZM5JWbBs6RrEhVvOcACYsZzsGuGNAMzewwAzouhkJqDGmHzEbsvpQD+"
    "LQMwdeSjb7QC/7fpO1tsbcIqn9JbljvNSZE191Lr7KW0KQpx1Q7luqPs+QOfDS7WnYW7GyVlU3denU9yPb071Hm3Bz"
    "odjkgJMln+5cJ9VR8cEFJKSZT4WuHeTxBX1VN076jIatdU96d6MscjdQkFZWpP/JQfaPjjl/exieM3iqG7FYNl2rM7"
    "CyoDoS7IaylNQdScc2B/Yo90eOObHs46uyHOkYsPo/Z4EW6S6O93dF7EtFML1cgMqcaaqbDY7XWhHN2uEMDM01NdNq"
    "nbh54iu2cbvCypBgzooSiq0N9fP2SSfZX/eMKPsud6TgHCsE2Z7Tbr0fd21m6tS1dk8ghuZBcVlyK7j2T5g+CvEfHI"
    "1SpuTw5XZwrU22NyLPrZrtPMdv7wkJjlLbanEglK2z1VHcBCfWAOe/BI0xXDrxB+iLgX5aRLbPMI1Woq3CQyo9VMLP"
    "ihWCptz4eaVDXb2bacvNsD4ES/DJIDtQR+11ca7CcxnjQu0MzKxILiHto7MjjqN23Z9rVtGsHZN50vcC2INeo73bQZ"
    "aOZOfabUPaQoeCknoRrOa6Fa9GjRo0RGjRrkDJAHedEWjbyboRNpbFmVt8Jeln9hCjKP9e+oHlH8I6qV8B8dVMcRu+"
    "M6yKRIqS5qpN9XGXHY0hR9eM0SQ5Lx4KJBQ35YUoeyNMpxWbxQb0vWqSpUxTdmWqw7zONnotKCA6tPmpxfK2j+XSR8"
    "Mb9K4g+LJNUvduO8hTTsuFSnsKYWtpIDEcJPRSUI6hPvdn1zk60lpzjJWXixogJZDaXOAzIGN3nruzwKvSsExYjWtz"
    "caD35ffgo/wCFvfODsRuemvVait1iFJbMZ5/GZURKjkusknHN4EH2hkZGdP1cOyW1W8q6tu03TpN/Cp0ZbTUKJJKkv"
    "KSnALKSQW38AICSQEnJ5cnWC4kOGy4uIL7sp8Kh2vaiYEl1S68tztZEhnuaQhLbYUlJBypK+5QABx1MFw7c3X+z/rT"
    "NZU4xdO3859LU5uItQYKz3cyVDLLvQ8q+oPcSe7XyCcm5XpG9k7ZkwIM8W06u/W+0Gt28MATTClDtGo7CDCiWcHQJl"
    "l+ADW9TI7abFGexVY3E2Bkyd0aXblQFjtT/ALqqkaQcJdRk5bWCAeZB6BzlwleAe8jW/br751ffrcypUTZdipUeBXI"
    "iG65JU56OmcEY/wCIeHcwlCfUU5nK04Bz0Gspv1xG1PiorFM242zZkRLflJTJqMiUnsS6R66y9jPIy13qPXmUM9fVB"
    "mHh94fFTlxrHsWMVoXyvVSsyEcpfI733j3pQOvZtD9VEnXcSUm60YzbRnpUQ5kilKkhrKgtMQZFwI7I+1KjSR44lWG"
    "XgRC6HtyqdbuwbfldO2L4eYlo1SJT7Vp67pvR8YVV+x9ZB8RGSf6lA8XVesR1ykdNP1tDwT0qjIZqd8uprVSPr/dzS"
    "j6K2e/11dC6fyT8DqZdodmLf2eoIhUlntZjqR6XUXkjtpKh5nwT5JHQfE9db/ruYMBsKpzccycz82DAaBaBzy/DIbF"
    "1afS4dJhtRIUVmHFaHK2wwgIQgeQSOg12tGjVlRo0aNGiI0aNGiLgjOtO3D2itTdGEWLgpLMpwAhuWgckhr+FwdR8j"
    "kfDW5aNEVfW9fCdX9s4dQm0lIuu03kFMph5gOKS35Ps9Q4kfvJHTvwnv1X1vBwxITHk3BYTK3WWkl6XbxUXHGkjqpc"
    "dXe62O8oPrpHXKh1HoJKQoddKjxIcKKZvpF3WHHMSqNK9Ik0qL6oeI6lxkD2XPHlHQ+GD304kvV3WQjR3keI145jQ6"
    "KVsSguuxHzJVX7o8aNRv3Z2g7fWvQBa3PHTEqaKef2bqE+qhmOkeslCu9QPUk8uSMkytw28JtE2foH/AGpbwqjQVwk"
    "CVGpc7+rhDvS48n33j05WuuDjIKug0benaWU3UBuPYqVUu7KS76dOhxUBPalB5jKZRjotJGXGwMEZUB7Q1DG+3EzeO"
    "/0iCmuvNRKdDbT2VNhZQwXeXC3lAnqpRz39Eg4GPHhY9ix4kIWdZVJeE9zjGIJMTHGgJ/lo6uXgeghzsMO+omqvc0A"
    "MFMOfDUKY94/tC7ivB66KNblLhRbYqMYwo6p7IdkhJJ53lA5TzLSSOUghPQ9SM6iqxRevDjJtu8atRZTVrXMypCo7h"
    "5ROjBQ5hj3Fjo42T17iOhOZj4MODp+8J0a+L6prjNuxyHadS5SClVRcHULWk/2I+PtnHug5Yvigt617stCZG3OveDa"
    "UBtpTlJpEdxJU3ICSG33QAXHiM47NASgAn2jg60Ztix7FnW2JZkEFmHWFtS6tKAC7UlwOLjkKZ1KviTm56CZyafQ/t"
    "rQDfWuQ0W/cKO9sexLliQlz0y7KuUNvR5mcIbUvo0/+HPsLHgR19nT86oS4TtxBLTN2/myO2IU5MoyyTgrAy+wnPXC"
    "0jnSP3kEd6tXB8Ke6x3H28RBnPdrW6LyxX1KOVPNY/ZOn5gFJ+Kfjr6tLRHEGFE7zfMaHnrvBXIxGgdpuR+EfNFNWj"
    "Ro1cUKNRdxJbiq232qqcqM72VUn/wD0+EQeqVrB5lj+FAUfnjUo6SXjLu9FybnU22TI7OnUWP2kpeeiFrHaOqP8LSR"
    "+usHvENpe7IYrJoLiGjVV68Xd9Gk0ClWVEcKX5wRVKlg9ezBIjNH5+u6fPLflpW4NQlUyWzKiSHYsphYcafYWULbWO"
    "oUlQ6gjzGth3QvZzcS/q5cLgKBOkqW02f7Nkeq0j5JQlI+mtW1DAYRD7ebsTxPtlwCziO7XZyGXzzTK7X8Wt7V69Lf"
    "pm4O5dap9mpeT6e/CbSH1tpGQhTjaQ5hRABVkkAk9Tqb+K3iJsZzZN7b+zbjcveoVp5Ce1W8qWqIwHQ4ElxQBUrISh"
    "CTlQGcnoNV+aYThF28RU7il3pPaDkOhKSiChYyl2eoEtn4hpILh/F2fnrkp7o3Z5mYM81t3qiCGNDWtc+vZJoK1rv8"
    "AKq3EC05gQnwCa3syakga6phOHrYmZaVPp9pU6IJd6V5xH3mtPuK9pMbm8END1lnuKwT3ITq1/ZnaKl7PWexSYID8t"
    "zDs2cU4XJe8VfBI7kjwHxJ1DnBTs+mhW65fFTZzUqskohdoPWajZ6r+bhGc/ugeemh11sCD1Le0auOJO0/MBuoFpnv"
    "vnDLRcZ10qvXKfQIapdSnRqfFT7T0p1LaB9VEDWmb5VC86ZYUh6xYnpdbLzaSEIS442ySedbaFEBSx0wD8fLSgVFhp"
    "ueZ9+Ua751R7zKuOC862k/hSnKEj5DWstW03WZC6xsB8U7GCp57FZlZX6l10va0bSaJnq1xX7eUx5TEKpybhkA4LVF"
    "iLkdf4sBP661mVxWVOTn7o25qzqfdcqUpmKD9PWOooo982vIQGIFVgtADAYCgyR8OU41sTS0vIC0FK0nuUg8wP1Gvi"
    "Fpfibacu8shyPV/871fCjV20t0alogq6Ne4U/tbA7xG7kyCTHs+gQ0+Ak1Nx0j/AApGvxXvxuus5FNtFsfulUhX651"
    "h9GuTf+J9vE9kMH+J9StqOjMhrePNZlO/26zXt0S05A8kPyEf667sbiYvmJ/9/t/CmAd5p9YAP0C061nRrOF+KVuMP"
    "bax3+J9CsXdF5EjAuHP+lIELi3pbJArto3JRR4upjJlND+Zs5/TW+WnvzYN7OpZpVzwXJSv+6yF9g9ny5HMHPy1AY6"
    "d2R8umsXV7YpNfQU1GnRpmfedbBUPkrvH566qS/FrECelcNrT6H3Wsj9FNYEXxHt7JzgoEA579HfpLaTULs2uYXJtG"
    "4pBgsJLqqHV1GTFWkDJSgk8zfd4HTYbdXci/LGodwoZ9HTUojcnsc55CodU58cHI19msTpBIdIIJjSLq3cwRQjj/RK"
    "42dkI9nvDI4pXLYUrvF5sIaU87uJbDJYKFhyqR2E45FZ6SUj5+2Pr56q/3WtCNsvudb+51IocOoW45PS5Lo8hkLjx5"
    "Q9ZbXKegQtPMts+6QR7g1f/ADIbNQivRpLSH47yC2404MpWkjBBHiCDqsHiU2Mh2fdNesmpBX9F64xzRJChktNqOWn"
    "B+JlwD5gfi1s5yCHtMQCuFCNrTmOOo38Sq8F90gb8Nx0PulM304/7xv6U7Bstx+zKAByhbSkmc+PNbg9gfhRj5nStV"
    "CpzKtLdlzpT0yU6cuPyHC44s+ZUSSddu6ranWfcdTolSa7GfT5C4z6PDmScHHmD3g+II1itQ2ZZcjZcEQ5GGGt2jM7"
    "yczzWc1NR5p5dHcSftyWQoNbm25W4FVpz6o8+E+iQw6nvQtJBSfzGrWOFzeaLR70ta74qhHt+5GUtS2Un1WQ4rlcQf"
    "+U8k/QfHVTA7+ums4Qbu+87WuC1H15cp7gqkQE9eyXht9I+SuyV9VasTH5T2RxoaHgfY05VUcPtNMPmOI/r0V8hGDj"
    "XGo82Avc3/tLb9Tdc7SY2z6JKOevateoSfmAlX11Ier6rrha0NJK3CEtpHMonwA6k/lqoHik3HcftTci6y5yyqy8qD"
    "GJ7x6S4U9PkwhwfXVpm9FeVbO013VJCuVxmmvBB/EtPIn9VDVKXGFVfQ7JtKkJUcS50ma4PNLSENIP5rc1UmMQ2H/I"
    "geGJ8gpYeBLtgPt6pUCck641zrjVtRL6SMqGe7VmHDdsy46LC25aQW33QmRVFpHVLroDshR+KGwlv+QaQvYi1G703e"
    "tWlyE80Nc1L8kEZBZaBdc/yoI+urlOBW2zW7yui7pSApcdtMdtRHc48orXj5JSB8laov/MmWtOTRXmcB5XlOOzCJ1O"
    "HIZ+icynwWKZBjw4zSWY0dtLTTaRgIQkYSB8gBrsaNGrygXB69NfPIkjHh5Z1V59pjxM3/snvLT27XrciHH7BCPR0v"
    "OIQB2aVkgIUnqSo5Jz3DUC2d9rTurQChFQWai2Pa7RaHc/RaCf82iK5yv7b2rdKFJq9u0upc3eqTEbUr/FjP66juq8"
    "JVgylqdpceo22+e5ykT3GgD/AoqT+mkhsb7ZqK4G27jt5tIHRS0NLaP5pUsfoNMft/wDaZbQ3wW23JztNfV3p5kPAf"
    "QEL/wAuookGHGbciNDhsIqsmvcw1aaFbDVeGe8aOkqt6+GamkdRGr8Pqfh2rfX68utPqlB3CtMKNbseTMjp75lAeTL"
    "Rjz7PosflpkLV3psa9QgUe56dKdVjDKng06f5F4V+mt0BCuv664uf6E2DaFb8sGna3snyw8Qt1Atqfl+7EJGw4/35p"
    "JaZf1DqcgxkzkxpgOFRJiTHeSfIpXg62AHOmauzby2r6jFiv0ODVmyMAymEqUn5K9ofQ6iGucJsWFzvWVclRtteSUw"
    "ZSvTIZ+HKs8yfoo6+XWp+E+b7MmP8Xj/Yey6eV6VaTMPmPY+60TRrq1+3dwNv+dVw2yqrU9vOarbpMhAHmpk+un8sa"
    "6lDumlXI2pVOmtyVJ6LbBw4g+SknqPy18dtXoxa1ik/WQSG/wAhi3xGHiuvlLSlZ39F4J2ZHwWSebDrLiD1CklP5jG"
    "pi4UZRk7C2slRyphDzH+B9YH6Y1EA6qT8xqUOERROzMVHg3UZyB8u3V/86+wfhG83pxh/6D/7LkOljcILuPopr1AHG"
    "btym8Nq3aywzz1Cgr9KSQMqUwcB1P5YV/Lqf9dWqU9mr06VBkoDkeS0pl1B95KgUkfkdfoxfPF59OMazw3UqDd7CDi"
    "otGnzVAf94YA5FH4qaKPmUHS3af7iisN1rby/LfeRzS7eliYjI65YdLSyPm24T9NIEoYOqcsLgdC/icOBxHhWnJTRO"
    "1R+0eeS41J3DddCbV3jtx15RTDmvmmyfLs30lok/IqSr+XUZcvTOv1iyHIkht5pRQ60oLQoeBByD+Y1NGhCNCdDOoI"
    "WDHXHh2xXtcCtyONouy15CsLYcbnNoPgc9k5+oRpsNIFwkXWn/tyo0xtf/D3DTlL6Hoe2YS+n/MNP7rGXiGNBZEOoB"
    "XsRtx5bsUMcX88wtiKwgEgypMWP08QXQo/onVLfGRKW9elq09AKgzREOBA6+s7IeV0+nLq47jZcKNmmEjuXV4wP0S4"
    "dUu8YDhVurDTk4RRIIH1bJ/66wi4xoY4nyp6r1ncceH3RsBw1V7cfc+m0av0CrUqjKbedlSpUR1hKUpbPKApSQMlZQ"
    "NRzcm1l22ouealblVix4TqmnpTkJ1LIKVcuecp5cE9xz1zpxeFjiUb2x2TmVHcW55M2AJyYVBpeO3mFtCR2pRk5LYK"
    "kgcxwOUgd+NRpxybqVK+7oozlKuj752+nwW5lNjxl8rSXASl0OJ7+0Sody+qQoDA8eLk7UteJbkSUiwQIFKB3aoS3E"
    "0NMXG8ARkLpoTQroo0nJMs9sZjz1mdMK44CuOWGe9avwc00O7g1yepIPoFDkKQo+CnVtsj9HFaul4H6MmnbNLmcmHK"
    "hUn3irzSnlbH+w6p14L2gp6+nfeEKI39DJBP+0auv4S2EsbAWry++h5w/Mvua7KDjGineB/4g+q59/cYN3qVL+jRo1"
    "dUCpu+2RhqRuzSpGDyrabwf/wBQH/t1XVr0N8T3BRaXE/Oizq3Keiy47QaThHO2cZ5VYCkkH1iMg93hpN75+xkUEuO"
    "W5cLS8ey2p5TZP0WlQ/zaIqrNGnE3C+y93dssOuR6e5UGEdeZDJWMfxNFY/PGl4ujYu+rQecbqFuTB2Z9ZTCe1x8wn"
    "qPqBoiwtA3Fua11JNMrc2KlPc2HSpv/AAqyP00we1v2i+7W2imm0VZybFRjLXaFIP8AIrmR/lGlcdZWw4ptxCm3EnB"
    "QsYI+h18aIrc9oftiaRUSzGvOkoYWcBT6AWD88jmQfry6dPbTiw2z3SYZXSrkjR3XscjM1aWio+SV5KFfRWvNzrKUG"
    "56ta8n0ik1GRT3c5JYcKQr5juP1GiL1HpKXUhSVZSRkEeI+eo/v7YWzNxVqk1GlpjVTvRVKer0eUk+fOn2v5gdUp7H"
    "/AGke520rjEeROXU6aggFk4Kcf8tXqf4eU/HVjGwf2oO326KWIVdIotTUAFKbBKc/Fs+uB/Dzj46wcxrwWuFQV6CWm"
    "oW13HsruDYC+2pbqL9oyTnsVcrFRbT/ALHf0Pw1K/DPatUtHaanw6xCcp1QdkSZK4ruOdsOOqUkKx3HBHTUg2/ctJu"
    "umt1CkVCNU4TnsvxXA4n5EjuPwPXWTxjWmkbEkLMjxJiThBjolL1MAaV0yGeiux52YmYbYcZ1Q3Kq51we7XOjW8VFV"
    "t8W1qtjeu9qXyjsK3AcyMdCX4ik/wC8Z1VBZG39e3IrSaRbkD7yqikFaIqXm0LWB38oWocx+Ayfhq5Ti/YCOIekKAH"
    "7WDE5vj+0cT/pqltZfg19foTjjUlqSewW0opWlYWeUpI6g5x1GqRDutf1ZAJaKVxGbsxh91ZaWljb+VT6JqrW4J7se"
    "2CvBypW45HvdU+M7S4Lim+1Uw2CHAFBWBz9oehP9mNLruDtBd21LsRq66OuivSgVMsvvNKcUkd6uVKiQPiRjVhNF4w"
    "7EsWVbNjXBccir1ZuE1HqtyNAOxmJfIAoLWPawokFSQQMDOeuK8921VQ7k3CmsVVyuVBE1xC6it7tfSEhXqLCh0KSn"
    "lIx0wRjXD9Gp625qbji0mBrCbzcHYjui7U4AUrQ44710Nqy8hBgQzLOJcMDiMDnjtONMMMFYRwhV1TT+ylT5uobhx1"
    "E/hdcYP6ADVrGMEjy6ap64TJCk2NtK7k8zczA+QqC/wD51cO5/WL/AIj/AK67iTwg02Fw8HELm43f8PsFAnGpHL2y3"
    "PjIZqkVZ+GedP8A1GqXeMRkt7n0xzweoUNQPngLR/7dXhcVVLNU2HuflHMqMlmUPhyOpJP5E6pY4zaby1SzKpyjD1N"
    "ehk+ZakLP+jqdexcI0I8R5V9EZ3XD5mEuPaKIAyegwPhoKyRjJx5Z186NXaqFMlwYSgmpXtFz666Yw8B58kpsH/fq6"
    "3hAmiZsFbqQclhUhk/Ah5Z/66ot4RKsIe7qYCv/ABWmy4Scn3+z7VA/xNAfXVzvAZcSZ+3NbpBVlyn1EugeSHUAj/M"
    "lWqMLsx4rdtD4in+qmfixh4jzr6pnNGjRq6oVqG6e6ND2ftCRcdwOOt09laWyGUcy1KOcAZIA6AkkkAAHUV21x27PX"
    "OU9hcZY5v71krH5tlWt94hbDTuRs/ctE7IPPuRVPMIIzlxHrAfXBT/NrzfXvbj1l3hVaQsKQqHIUhCu4lHeg/VJB0R"
    "ek6hb32BcePQLupDq1dyFyUtKP0Xg6y9btG2L7iD7zpdNrTCx6q3mUO/krvH0OvM1S79uSiqSYNdqMYJ7kokr5fyJx"
    "qyX7KziwkuXLNsy6amp1U5QDbr6gBzk4bVjuHUlBIHvIzoicfc/7PTaTclpwqpCqY+r2VNYdQk/JeSP5VDSZbu/Y51"
    "KGl+VZdUTLSMlLCF4V/6bh/0cPy1bODka50RecDc7hG3L2rmOsVS3pLgRnHZtqSsjz5FAE/y51DkiO7EeWy+0tl1Bw"
    "ptxJSpJ+IPUa9SVaoFNuOCuFVIEaoxF+0xKZS4g/RQ0m/FzwT7NvWJVromxBRHIrZKEI9dDjh6JQgkhaCT+6rAAJx0"
    "0RUY6+kLU2tK0KKVJOQoHBB+GspdjVKZuSpN0NTy6Sh5SYyn1BS1IHTOQB39SOndjWJ0RNRwb8Qm6FI3Qo9CoddkuI"
    "kKwouKKlgDuBPvgqKRhee/w1fzG7QMN9qQXeUc/L3Z8cfXVKn2S+zq7y3jNySGOeFTf2nOpPTDeFfq4Wh9Dq68aIud"
    "GjXB0RIRxd1BLvETGGekKDF5vhjncP6apYmPmRLee8VrUvPzOdWq8WV7pdvvda40uAt02JLZZXnpzIZ9HRj5rUNVSq"
    "78eXTVVmMd52Aep9lKf0xxPouOY9OujOSNca5Hn5ddW6qJWJ8JNOUu1Nn4uMqekocx8FVBw/wCg1b8s5cWfxH/XVYH"
    "CFbKhduztJUjCokOE+6MdxDSpCv1Vqz0dRqhJYwQ7aSfEkqaN3yNnoFg76oAuqya/RiMmfAfjpH4lIIT+uNUocWNBX"
    "Utp6dP5Mv0arcrnmluQ1yn/ADsJH82rzASkgjvByNVecU21h/pLuXZLbR5am08/T0471nEqPj+dPJ9TrKa7LBE/iQe"
    "WvlVIWLru3D281WbY9n1HcK86Fa9IS2uq1qcxToiXV8iC66sIRzHwGVDJ0zO2nB1akmfe0q8rtqlToFEuWLZ1McsmA"
    "JMisVR/PqspewOVsJyR3nw8MqtS6nModWiVGA+5DnxH0SI77R5VtOIUFJUk+BBAI+I1ZFR7TufiVsS0Zm5u5lVarrs"
    "JN40SyttLcZRPWh2WmL95uLT2aHHudXOoJJWlAWrocjVxQpIbkosjht4iqhS0zm6q9Z1wqY9KY6JkpYewTjJxzJBBG"
    "emSNWu8G94x7W3mfpKX0mmXBGLcZzPqrIHbMH6oJH11UJvBYz+2O6922pJqjVafotVkwV1Fo5TJLbhSXOpPU4yQScH"
    "Izpu+GHcuTV9vaFPiyOW4LSkNw1rz63ZpJXEcPwwFNn/ljz1QjflR2RdD2T92+dRxcrDe1Dc3Zj7/ADcruB1Gudazt"
    "vfELcayaTcMEjsZrAWpAPVtzuWg/FKgR9NbNq+q64IyNUk/amcObm226K7op0UopFR/aZQn1UpUo4/wrKkfIo89Xb6"
    "h7ik2FgcQG1tRoT7DbtQQhbkNS+mVFOFNk+AUOmfAhJ8NEXm61nLKu+fYtywa1TXCiTFXzcuSA4n3knHgR/8APhrKb"
    "q7aVTam8p9BqjDrS2HFBpbqOUrQCR1HgoEEEeBB1p+iL0F8EvFrSOImwITD81P9I4rXK4h1QC30pAyT/wCYn3h49FD"
    "oejN68y2ze81w7KXbGrdClusltxK3GkOFHNg9FA+6odcH5g5BI1dhwwfaDWXvHZoer9RZpFXiNZfWscqXSB1BSMlLn"
    "4e5Xuk9wImymzWKdEelSnm48dlBccddUEpQkDJUSe4AeOqc/tLuNcbj1ddj2tKUmkReZLjiCQVAjClnyUsdAD1Sgnu"
    "K+ma47vtInruEyzbFdVHp4UUOu5BKiD7TmOhI7w2MgHqrJ6CteTJemyHX33VvPuqK1uOHKlKJyST4k6Ivy12qXTZNZ"
    "qMaDDaL0qS4lpptPepROANdXT4/ZpcIUjda92bsrkRaKFCw4CtOMoPl+JfVI8k8yvLRFYh9npsI1stsfAceZCahVEJ"
    "dKinCi0MlJ/nUpS/kU+Wml1+bDCIzKGmkJbbQkJShAwEgdAAPLX6aIjWu7iXaxYdj1u4JBAbp8Vb4B95YHqJ+qikfX"
    "WxaUjjn3KxEpdh09ZckSlomTUNnJ5QcMt/NSvWx+EeevCaCpRVycVd1rpu08hl53NQuKpJaVk9VttHtnlfLnUyNLzw"
    "5bMq383ZpdoCe5TGZDMmU+/HjGTILbDK3loZZBBddUEcqUA9SRrM8VV8IujcldJiPB6m28192tLQcpceCiqQ4Pm4Sk"
    "HxCE6kTgq2bt6/qPeNzP0a4L2um3nYhgWtalYRTal2DnP2s1pRBW4WilCQhHXK8npqtL1LDEP7jXlp5UUsTAhuz4fN"
    "YLePg2nbUbe1a5lXVTZdRo8mKir2sttaKjSWpZWYfpBALfbKSjK2kqJbJ8R11A1rUN65rjpdIj5L9QltREADxWsJH+"
    "umT4yLcrW1dFtS2YFx3aixrmS7dbdp3kyI9VgTFOKZcVMSAC6s8mUOK70k4A7zofCRbJq+6qKwtHNGt+K5USSOna47"
    "Ngf8AqLSf5Tr2ZiGFBc8Z0w46eaQm33gFWicHlAbqm9lSqDSB6HR4LqGiB0GSlhv/ACg6eDS38Dtomk7e1WvOIIcq0"
    "zsmlK7y0yOXP1WpX5aZDUkGGIUNsMaABYvcXuLjqjSm8cNlvR3rcveCnldZWIElwD2VAlxhR+oWn8tNlrXNxrJjbi2"
    "RWLdlYCJ7BQhw/wBm4Ora/ooA/nqQgEUKxBpiF55eJGxk2RulUvRWexpVVAqsEDuS26SVI/kcC0fy6kLh73ZgtWr93"
    "7g7yXZadsWupblHt214xXUZfpKVpkNxpJITHQU+2FK5TzghJPXUpcT21Uy47GqUZ2KpFzWi88+GseupgHEpr48pSl0"
    "fAL89JTb6qY3X6aa0iSujiS0ZqYSgl9THMO0DZUCAvlzgnpnGqssSGdW7NuHLQ8x51UsTE3xkfhU8cQlv7f3rZFCv3"
    "aCzbht626cgUm4BU21PttTVOLUytUsuEPOuoySlKUhACQfaGtB2A3OTthfjMqaVqoM9HoNUaR1PYKIIcA8VNqCVj+E"
    "jx05j132LxTQ0WJtdtDclVs634TjUNVerqKLb9vAoUFT5AZCu0e71lb7qlKIOE94KRbn23aVoSIFLt24Hrjq0QyGKx"
    "NYSg05x1DyktLhOD1nGlNhKsrSk5OposNsZhhuyKwY4scHBW/8ACBvGLAulyz6vLbVRKu4lyHJSvLSH1Acikq7uR1P"
    "Lg+fL5nT2A5GdUE8L28CK9TolhVmRy1KOCmhSnFY7VJOTDUfPOVNnzJR4p1bDwq8SDd6wY9o3NJ7O5IyOzjSHzgzkJ"
    "8Dn+1SO8e8BnvzqCXiudWFF77c9+wjcfI1CziNA7Tcj8omW0a4Bz3a51cUKSn7QDgihb725JuSgxuzuOMkuuoZRlbp"
    "A/rEgd6sABSfeABHrAZpIuy0qpZNckUmrxlRpbJ6g+yseCknxB8/+uvUYRnv0nnGZwB0Df+lSavRIzUG5E8znZt4QH"
    "lnvUg9yVnxB9VXjg+toiod13aZWZ9Fdcdp82RCccbU0tcdwoKkHvSSO8Hy1uW7myN07MV+TTbgp7zAacLYfLSkpJ/d"
    "UD1Qr4H6ZHXWg6IgnOuNfTbanVpQhJWtRCUpSMkk9wGnJ4P8A7Pa6d8qwxUq5EVTaCysKd9ISQkDyXjvP/ljr+8UjR"
    "FonB9wh3BxG3pCSIakUNCw4466khC0g9VKPg2PE96j6o65Ivm2q2wo20dmQrdojIbjsJBcd5QFPOYAK1Y+QAHcAAB3"
    "a/HabaO3dm7VYolvQ0MNJSntXykBx9QGMqx0wO4JHQDu1u2iI0aNdGt1uDblKlVKpSmoUCK2XXpDysJQkeJ//ALroi"
    "wu5O4FM2ys+oXBVHAGIyPUaBwp5w9ENp+Kj0/M+Gqk+InfGdQaTXL5qMgKuitPOMUtGfZeIwpxI/cYQQB+IoHnqaeJ"
    "PiERuhVJlVmylUexKElTqC6OoT3dqpPvOrPqoR8QP3jqr/ePdOZuveLtUdbMSnMo9Hp8AKyI0cElKc+KiSVKV4qUfD"
    "GqMX893UNy/dw2c9d3EKdnYF88vfl9+a1u2KZUrjuilU6lRDUqvNmNMRIhSFmQ8tYCEYPQ8yiB189WFb8SKHT02lE3"
    "q2ir2y06nxuzp+4W2T0d2CuYs80hSmmQG8KcBPKlztE5I1B/BZsZd0upUndSg3FadAqMCoyo9Ci3ZGcfYqMqPFMiQF"
    "ciFJZQ2yebtVlPKeoIIzrJbycQkG3bArtFtSmXTtPctxhLdwWOXBMtybFkNFz02Kl8c8da8oUnlHsrBCgBq8oEt27d"
    "xxbr3Hrk6nVmvXBSTJW3AqFzSC/UHoyThsvKJ9rHgOgzjTVcK+3sii7bQ1NR1KrN2y0PNt49YsJUW46f5lqcV8uU6V"
    "faLbx/c+/qZQm1FmK6ouzJAHRiMj1nXD8k5A+JA8dW9cHe3Dd1bgOXIqII9Dt1tDUJjHqpc5ORlA/5bYz88eeqEX82"
    "M2CMm9o/6jxx5KdvYYXanAevsnEsK02LFsui2/HA5KfFQwVD3lgZWr6qKj9dZ7Ro1fUCNGjRoiUHjK2tdo9Yi7h0ho"
    "BDy0MVNITlKXAOVt1Q8UrHqK+Qz7WqiuI3aZO3N4JmUplSbYrHNIp57+wVn9rGJ82ycDzQUHx16Ja7RINy0abSqlHT"
    "Lp8xlTD7K+5aCOvyPiD4EA6rJ4jdgGaDLq9hXLzqok7/iaZVg3zKbIyGpCR+8jPI4nxSVDxTqnGaWOEZgyzG0e4zHM"
    "aqZhBBYTn90rPCBdEjdKt0faW87gkv7eU9qdV4NmNzm6axXaiE87UN2QeUftFDoXFHGCE4JGtp3EoU3iTpFRsyk7UU"
    "O2dz7OrMx2oLtiJGhUmmUNqOMNPy0uFDy+1SopcWrJ6gE83RUb6sirbdXTOoVajhidFXg8p5m3EHqhxCveQoYUD4g6"
    "bThaupW+dDG2L1FVAsO1KE9cFWtGzgtFTvia0tKUNuryVrJK0kpT0SlCikd3Laa4PaHNNQVEQWmhSoX5TKBbd4yo1p"
    "XBIuSisFtUarPQlQXHSUJUr9kVEp5VlSc568uR36arYfiHRuEqFSa7OFPvdgp9EqKnOzTU1D2cq6BEkYGFdA5jwX7X"
    "c4juG+ZflQseg2PtdAoO7iqfKqNy2faDqnY1Kg86PQvSVOLKUSSkq5xzDmynpkjSXVOmTaDU5VPqEV6DUIjqmJEaQ2"
    "UONOJOFIUk9QoEEEHuI1BGgdbRzTRwyPzMHUetCpGPu4HEHMK/Hh/4vWKoGLbv54QKshXYtVZ4dm28e7le/u3Pj0B8"
    "cHvahtxLqApJCkkZBByCNee3aTiqVGYj0W//SKhEQlLTFdZHaS46R0CXkk/t0DzyFgdxUPV09uyvFJcu39JiyaRVI1"
    "42Ws8qEl4uMo/Chz2mVfgWB/D46iZM3XCHHF12mw8D6HFeuh4XmYjzHFWT6NQztzxYWFfyGmXqj/R+prwPQ6qQ2CfJ"
    "LnsK/MH4amJl9uQ0lxpaXG1DKVpOQR5gjV5QqNt6OHmzd9KK7CuOmtrkKbLaJraE9qkeSsjC0/hVn4YPXVV2/8A9lB"
    "eNrXChyy0KqlLkPcqfR21vJQCf3RlaPkcp/Fq57Roirz4VPssaHt+Ytcvo+m1NOFCIlQK8+SlDo2PgjKvNfhp/qNRY"
    "Fu0yPTqZDZgQY6QhqPHQEIQPgBrva4zoi50awtzXpQrMgqmV2rRKTHAzzy3koz8gep+QGlq3O45qdDDkCxqeqqS1ko"
    "TUZyChkHzQ37az5Z5R89eEgCpRMVfm4lA22oTlWuCoNwYqchAPVx5X7jaR1Ur4D641X3xC8Ss3dFuZLqMtFs2JSyHV"
    "IfX6oPurdx/WOn3W05693irUOb68REajVJ6p3/XZNbuRScs0OM6kyAPBKh7EZHzHN5JPfpI91t57g3YqSF1JxuJS45"
    "PodJiApjxgfEAnKlnxWolR8wOmqJjOj9mBl/LTltO/Ib8lPcDBV+ez32fdZzfTfSTulObp1Obdp1qw3OeNEcI7R9eM"
    "du/joVkdAB0QOg8Sf3pnDTWY1XsWNeVfoO3kS8Ibs+DMuGUUBlhOQ24+2hKltJdOORSgAR63cNRtSqHW3ID9dgU6a9"
    "ApziC/PZjLWzHXnKOdYBSkk9wUeunmsreOhcYNj3NRqg/atib+1ensU2dd1ea5YlbpTP9clCjlEWTyJSVFKfXS1hJT"
    "7tuHDbCbdb83neonOLjUrbNxYF58Ke0qbut+z6PK2uuRhuj3lZa5SptEdldkGkVCDKZXzdjJQkZIUFJXlCwcpwiG8+"
    "7VV3uvyTc1UixKcVMMQ4tPgJKY8OKw2lpllvmJUQlCQMqJJOSe/XZ3Wq1HoFerNo2BdddrW3rUhtTRqDhZamvoRyrk"
    "hhJ5QkrKyjI5ghQz1zqQeGPZVFdlt3rcEVLlDhOkQIjw9WoSU+Y8Wmzgq8FHCP3sYRoogsvEV0A2nQfOOS9YwvNFMX"
    "DLs1OtG2YccQ1PXfdamcxQnDjEcnLDB8iskOLHgAgHuOredpduou1lh02345S46yntJT6R/XPq6rX8s9B8ANQdwhbM"
    "PQm17hXA0pVRmhX3ah4eshtXtvkeBX3J8k5PiNNDrGXhGE2rzVxxJ3+wyG5ZRH3jhkMkaNGjVlRI0aNGiI1o28O09M"
    "3ftF2kzcMTGyXYM4JyqM9jofik9yh4j4ga3nRoiqC4g+H9y4xItK5m0UW6qSFJptTdyW0gnIbWr3o6z1ChnkJz3FQ0"
    "h1Sp1ybWXe9Ge9Nt24aY6UlTTqmXmVY6KStJBwQchSTgg5BwdeifezZGj7zUEMSSmDWYyT6DU0pypon3Fj3mye8eHe"
    "OvfWpv/w9Jqjy7WviGqkV2C2U02tMo5y23k8vX+2jk56d6cnlwcpNJwdLkvYKtOY1G8eo5jHOcERBddnofQ+/wRFsT"
    "vftNaWzFxqr0ypQb4m0Sq0urQUxHZRuV551t+nSRIK+RhcZ1HUqHrD97ONaTw/UZPE/xNzrl3NfE+hMNzLru6UEhlK"
    "ojDZcd6I5eULVyI9XGOfpqItx9rrg2trZp1dh9l2gK40ppXaR5bef6xpwdFJ/UdxAPTUp8MXFBTuHS2dwI5smHdFdu"
    "GLGYgS6i7mNFLTvaAOs4/aoK+RZTkBRaSD0zq0x7YjQ5hqConNLTR2a611cJl6sU6hVSFSW2anc4l1OmWQ26t6sRqW"
    "2guplPIKfUa5AQCshSuXODnUU2Xf9w7eVP0+3avJpUhQw4WF+o6n91xBylafgoEacOzajc1R23adarhuTfniDqBpQn"
    "KkB16mURLoQ8pZSf2ReWkgp6BLTRwBjW5cV1A2rpez13Uxt+wJVNtqHTKLYU+35rTtfly2lBM5UwNnm7Po6VJdGASC"
    "k+t19c1r2lrxUHavAS01BUFWlxiQpKEMXhbvI4eiqlQcIJ+KoyzyH+RSB8NT7tzxO02Fymz90BSFnGIUyUunnPkW3f"
    "2R+ijqvufZVeplu0mvyqRMYodWW83AqC2SGZKmiA6lC+4lBIyPDI10KXS51bnNQqdEkT5j3RuPFaU64s9/RKQSfy1U"
    "+mLP0nlu7MeBx8CFL1gd3xXyVy1A4st2o7CVtvwbhYA6O+hNvhQ/jYUM62Vrjd3GaSEu2jTFqHj6LKR+nNqkTtJtFl"
    "uN/toMtpRSsAqacQod4I6EH4ayrO4d0x0BDVyVdpA91FQeA/wB2vaTI/c08iPUp+UdD5eyuel8Zu6NQQREtqnRs+8m"
    "nyHMf4l41HF78Vm4JZWK9fcK14+OqBJjQDj6HtD9Ouqn514V2ppKZdaqMpJ7w9LcWD+atdOlUyZXarDp0COuVPmPIj"
    "sMtjKnHFqCUpHxJIH10uzJ/eByPv6JWEND4/wBJ2L24obFpshyRIrlSvSpknPoKFlBPxkP46fFKFagu9+LK67gbeiW"
    "+21Z9PcBQr7vUpctaT4KkK9YfJAQPhrVbH2SrNz7403bCrrNsVx+rCjylzWVOCE8V8h7RKMnAVgEg4Gc5x11vG3XBh"
    "eu4lx3FSBUqDbi6PXTbAfuCaYyZtVPackNgBKipxQbURkBIGMnQSrXGsUl/HLwFB5VTrCO4KffxzUPMWlX6vbVTudq"
    "lzZVEgyG2JtUS2pTLLzuShK19wUrlOM9+NMbwQ2BaNbpm5Ny7l/dTW2kGnM0eqTZMRcidCfmOFMaRE5AS0pDjeVOK9"
    "XlyOudTTwx2RbNm7Fw7cr9Am1Bncm4ptg3tM9KcUbdnIWPu0pjJHKT2h5+0V1HUA46FY7Mvm5+DXeG8bXrtDh16EQ/"
    "QLltmpFQi1OPzd2R1Se5xtwdRkEdCRq4oU5G2VwRNi7Gq2ydau6jWXeFvLmIiTbgnLaty46PUFoWuoFsIU3KkIZBDS"
    "HMp6gYUUkCufc2NbEPcK42LKky5lotT3kUqROH7Z2KFkNrX0HUpwe4d/cNbfv5v/U996vRQ5TIlv21b0JNLoNEikui"
    "nw045Wi+sdo8emeZZPUnAAONbRspwzybnREuK8Ev0y3F/tI8JJ5JdSHgUg/1bR8XSOvuAnqIYsVkEVdrkNSdwWbGF5"
    "wWD2D2If3Ln/e9ZD0K0YbnK++30cmODr6Ozn3j7yu5AOT1KQbQeGXh6/wC0WdDrVVp6IFk0sJYhwGklDT/J7LLY/uk"
    "+8r3jnvJJ1+XDvw0P7j/d1RqsEUSxIKA3DhRkloPoB/q2R3hvPtOd6jnqSSQ9dPgRqVBjwocduLEjthplhlPKhtAGA"
    "kDwA1DDhOc/rove0GgHudTyCzc8BtxmX3X7IQltCUISEoSAlKUjAAHQADwGudGjVxQo0aNGiI0aNGiI0aNGiI1qm4+"
    "2NA3ToKqXXonbITlTElv1Xoy/3m1eHxHcfEa2vRoiri354ZapYdNlwK7SmbvseQvmEgoPI2e4KVj1o7oHvpOD5kdNI"
    "tuZwl1CF21RsV524IIypVJewKiwO/1QOj6fijCvNA16BHWkPtLbcQlxtaSlSFgFKge8EHvHw0u+6vBrb91KdqFpvIt"
    "mpk85i8pVDcV39Ejq2finI+Gqj4BDjEgm67XUHiPUUKlETC64VHzJUSWHf11bPXemuW1PfoFwREPRhIS2ntWg4hTbi"
    "cLB5SUqUM4yPDB1q+VOL65Uon6nVnW+XDdKacLW5FmmUQORqvxzyu48OWWgEK/hdCvkNK1dnB4+h0yrOuViVg86INY"
    "xEfT5BLwy0o/ElHy1j9T1f67S3fmPHTmAsurDu4a+RU1s37D4deCDaqtz4rsbc4ouCFbNPmsFC4IlyQiRUlIV1yhpv"
    "s28jBU6T1AOoh4Irqc24n3hctXh1umWlWIH9FJN8UDBl27KlKSpmQjrzdS2QeXBIzg56GLN5qDu1UayazuQ1ctVnJa"
    "SwKrVluS0FtPspS/lSSkZPQKx1J8dYzajfa/Nj5U+RZFxyKGqehCJTSENvMvhB5kFbTiVIJSeqVEZBPQjVpj2RBeYQ"
    "RuNVE5rmGjhROXVOGWdu9vfvDVt456avOsdylUR5VszYdIcrTzqQluSt+YotpWGEdosE8y1eqOo66BQ+DTb2mXFuI7"
    "dF7VeValGu+DaFFm22xHfdlvSiVIedKlcnIhvHNydSc47sGG9vOLG9rCq12TZjNHvhF0yWZ1Wh3hBFQYkymllbUgpJ"
    "B7RClKx1xg4II6amDhK4j6BRJV7L3BuyiUVqsVyFX1QataS6jCW+06panoyYyk+jvoBIQkpLZBAOOXWaxX3G4N7Lh3"
    "LcsOXWKzIjW/u1T7GkhLjTZXTJC1oL+eQ4eynofZ/Dr4vbZ3bjanYDderLtadWL1t/cGZZcOe9VFtogsj9pHlKbSML"
    "WAw4jwBKyT3DGrVLjerttbs7s1y0KXR5tv3lcX34xFuWnJlqivNPrciyEJKgEvI5s9eYZ8DjUU3lxA3rfQvVmoVBpE"
    "G8KuiuVeFGjIQ07LQVlDicgqRjnV0SRnPXOiJ8KdFhWtuduPT9tJ0Hbq4t0LBodz2VNZkIhNoeRyOSYTTyzhHbKbdB"
    "BUAeUgnWrX/AL97c7T8UF+XFIrEh9+8LfhyHK9t9IjTJdArA7P01thTh7MF1TKkqcSchLnQ9TpCZFRrl2KpsN+XPrK"
    "4bCYcGM44uQWWgSQ02nrypBJISkYyTqQ7X4XNwbkQ29IpKbdhK6iVXnREGPg2cuK/lQdQxI0OD+o4BZtY5/dC2+/+N"
    "O8JW7+4F5baSahtnCvMpVUqVCmB9Lq+TlW7zFA5VqPMrmSApJWrCuuoktCwbu3erzyaTBl1qYpXaSpry/2bWe9bzyz"
    "ypHxUfz0y9jcKNpUF5hVZfl3lUiocsRpCosQny5R+2d/NHy06W13CJd11wIbM2HHsa12yFNRBGDSgPNEZOOv4nMH56"
    "r9dFi4QW03u9BmedFmGsb3zXcPf/wCpQtoeGWi2bPhuSmEXtdjigGGW2FOQmHPANtEZkLHgpYCR4JPfqwnZfhEcXKa"
    "uLcbMqUohxFFUvnGfAyFDv/5aeg7ifDU4bY7KWptNE5aJA5p6k8rtTlYXJc8xzY9UfhSAPnre9SwoDYbr7jVx1OfDc"
    "NwWLohcKZDYvlppDLSG20JbbQkJShAACQO4ADuA8tfWjRqyo0aNGjREaNGjREaNGjREaNGjREaNGjREaNGjRF8PMty"
    "GVsutodaWOVbbiQpKh5EHodRDe3Cjt7eSnHm6a5b81fUv0hfZJJ8y0coP0A1MOjREm9c4JLooanHLVumLLbOSGZHPE"
    "cUPIlPMg/XGobvPhJu9xS1V7a2nXB35ktU+PIWf52cL/XVlmjA8tVny0GIbzmCu3XxUjYj2igKp1rfCnarK1/eO1tQ"
    "pjnvFhc6OB9FFQ1rT/C7tzz9bfrrH4RU1D/VnOrse0X++rHzOvhSQrvAPzGdYfSwxkXf9zvdZda7d4D2VLULhc2+Kh"
    "2VoVqcc9zlRfVn6IbSdb5bHCVDeWn7l2YVJUe5yZClSf1eXy/pq2tJKB6pKfkcaCoq9pRV8znT6SGc6ni53unWu0p4"
    "D2SB2dwlbmKZSzDpNMsyGe9KFsxMD+BhJUfrqVrT4Fqaw4l+6LkkVJZOVx6c12KSfi4vKj8wBppcY0alhwIUH9NoHA"
    "LBz3P7xqtSsjae0duWwLfoUSA9jCpXL2j6vm4rKvyI1tujRqdYI0aNGiI0aNGiI0aNGiI0aNGiL/9k="
)

CUSTOM_CSS = """
<style>
[data-testid="stSidebar"] {
    background-color: #f8fafc;
    border-right: 1px solid #e2e8f0;
}
.brand-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-top: 4px solid #f59e0b;
    border-radius: 14px;
    padding: 0.85rem 0.75rem;
    text-align: center;
    margin-bottom: 0.85rem;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.06);
}
.brand-logo {
    width: 82px;
    height: 82px;
    object-fit: contain;
    border-radius: 50%;
    margin-bottom: 0.35rem;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.14);
}
.brand-title {
    font-size: 1.04rem;
    font-weight: 800;
    color: #0f172a;
    letter-spacing: 0.02em;
    margin: 0;
}
.brand-sub {
    font-size: 0.75rem;
    color: #475569;
    margin: 0.15rem 0 0.45rem 0;
}
.brand-pill {
    display: inline-block;
    background: #fef3c7;
    color: #92400e;
    border: 1px solid #f59e0b;
    border-radius: 999px;
    padding: 0.14rem 0.72rem;
    font-size: 0.72rem;
    font-weight: 700;
}
.nav-section-title {
    font-size: 1rem;
    font-weight: 800;
    color: #0f172a;
    margin: 0.2rem 0 0.55rem 0.15rem;
}
[data-testid="stSidebar"] [data-testid="stExpander"] details {
    background-color: #ffffff;
    border: 1px solid #dbe4ee;
    border-radius: 13px;
    margin-bottom: 0.4rem;
    overflow: hidden;
    transition: border-color 0.15s ease;
}
[data-testid="stSidebar"] [data-testid="stExpander"] details[open] {
    border-color: #0077c2;
    box-shadow: 0 2px 8px rgba(0, 119, 194, 0.08);
}
[data-testid="stSidebar"] [data-testid="stExpander"] summary {
    padding: 0.52rem 0.8rem;
    font-weight: 600;
    color: #1e293b;
}
[data-testid="stSidebar"] [data-testid="stExpander"] button[kind="secondary"],
[data-testid="stSidebar"] [data-testid="stExpander"] button[data-testid="stBaseButton-secondary"] {
    background-color: #ffffff !important;
    color: #2b3a4a !important;
    border: 1px solid #e2e8f0 !important;
    border-radius: 11px !important;
    padding: 0.45rem 0.7rem !important;
    font-weight: 500 !important;
    margin-bottom: 0.12rem !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] button[kind="secondary"]:hover,
[data-testid="stSidebar"] [data-testid="stExpander"] button[data-testid="stBaseButton-secondary"]:hover {
    background-color: #f0f7ff !important;
    border-color: #0077c2 !important;
    color: #004e89 !important;
}
[data-testid="stSidebar"] [data-testid="stExpander"] button[kind="primary"],
[data-testid="stSidebar"] [data-testid="stExpander"] button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(90deg, #004e89 0%, #0077c2 100%) !important;
    color: #ffffff !important;
    border: none !important;
    border-radius: 11px !important;
    padding: 0.45rem 0.7rem !important;
    font-weight: 700 !important;
    box-shadow: 0 4px 10px rgba(0, 119, 194, 0.25) !important;
}
.profile-card {
    background: #ffffff;
    border: 1px solid #dbe4ee;
    border-left: 4px solid #f59e0b;
    border-radius: 13px;
    padding: 0.75rem 0.85rem;
    margin: 0.35rem 0 0.55rem 0;
}
.profile-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.35rem;
    flex-wrap: wrap;
}
.profile-name {
    font-size: 0.9rem;
    font-weight: 800;
    color: #0f172a;
}
.profile-user {
    font-size: 0.73rem;
    font-weight: 700;
    color: #334155;
    background: #f1f5f9;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 0.06rem 0.42rem;
}
.profile-zone {
    font-size: 0.76rem;
    color: #475569;
    margin: 0.25rem 0 0.48rem 0;
}
.role-pill {
    display: inline-block;
    border-radius: 999px;
    padding: 0.14rem 0.65rem;
    font-size: 0.73rem;
    font-weight: 700;
}
.role-admin { background: #fff3bf; color: #8f5b00; border: 1px solid #f59f00; }
.role-conta { background: #f3d9fa; color: #862e9c; border: 1px solid #cc5de8; }
.role-super { background: #e7f5ff; color: #1864ab; border: 1px solid #339af0; }
.role-emp   { background: #ebfbee; color: #2b8a3e; border: 1px solid #40c057; }
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.logout-anchor) + [data-testid="stElementContainer"] button {
    background-color: #fff5f5 !important;
    border: 1px solid #f5c2c7 !important;
    color: #c92a2a !important;
    font-weight: 600 !important;
    border-radius: 11px !important;
    padding: 0.5rem 0.7rem !important;
}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.logout-anchor) + [data-testid="stElementContainer"] button:hover {
    background-color: #ffe3e3 !important;
    border-color: #e03131 !important;
    color: #a61e1e !important;
}
body:has(.login-page-marker) [data-testid="stMainBlockContainer"] {
    padding-top: 2.35rem !important;
    padding-bottom: 0.6rem !important;
    max-width: 96% !important;
}
.login-brand-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-top: 5px solid #f59e0b;
    border-radius: 18px;
    padding: 1.5rem 1.8rem;
    text-align: center;
    height: 430px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    box-shadow: 0 6px 20px rgba(15, 23, 42, 0.07);
}
.login-brand-logo {
    width: 138px;
    height: 138px;
    object-fit: contain;
    border-radius: 50%;
    margin-bottom: 0.85rem;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}
.login-brand-title {
    font-size: 1.75rem;
    font-weight: 800;
    color: #0f172a;
    letter-spacing: 0.03em;
    margin: 0;
}
.login-brand-sub {
    font-size: 0.92rem;
    color: #475569;
    margin: 0.35rem 0 0.9rem 0;
    line-height: 1.35;
}
body:has(.login-page-marker) [data-testid="stVerticalBlockBorderWrapper"] {
    height: 430px !important;
    min-height: 430px !important;
    border-radius: 18px !important;
    border-top: 5px solid #f59e0b !important;
    padding: 1.25rem 1.75rem !important;
    box-shadow: 0 6px 20px rgba(15, 23, 42, 0.07) !important;
    display: flex;
    flex-direction: column;
    justify-content: center;
}
.login-form-header {
    text-align: center;
    margin-bottom: 0.65rem;
}
.login-form-title {
    font-size: 1.45rem;
    font-weight: 800;
    color: #0f172a;
    margin: 0;
}
.login-form-sub {
    font-size: 0.86rem;
    color: #64748b;
    margin-top: 0.15rem;
}
[data-testid="stMainBlockContainer"] h1 {
    text-align: center !important;
    color: #0f172a !important;
    font-size: clamp(1.45rem, 2.3vw, 2.05rem) !important;
    line-height: 1.2 !important;
    font-weight: 800 !important;
    padding-bottom: 0.45rem !important;
    margin-bottom: 1.0rem !important;
    border-bottom: 2px solid #e6eef6;
    word-break: keep-all !important;
    overflow-wrap: normal !important;
}
[data-testid="stMainBlockContainer"] h2,
[data-testid="stMainBlockContainer"] h3 {
    text-align: center !important;
    color: #1e3a5f !important;
    font-size: clamp(1.15rem, 1.75vw, 1.48rem) !important;
    line-height: 1.25 !important;
    margin-top: 0.9rem !important;
}
[data-testid="stMetricValue"] {
    font-size: clamp(1.22rem, 1.75vw, 1.85rem) !important;
    overflow: visible !important;
    text-overflow: unset !important;
    white-space: nowrap !important;
}
[data-testid="stMetricValue"] > div {
    overflow: visible !important;
    text-overflow: unset !important;
    white-space: nowrap !important;
}
[data-testid="stMetricLabel"] p {
    font-size: 0.88rem !important;
    font-weight: 600 !important;
    color: #1e293b !important;
    white-space: nowrap !important;
}
.users-legend {
    display: flex;
    flex-wrap: wrap;
    gap: 1.15rem;
    align-items: center;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 0.45rem 0.85rem;
    margin: 0.25rem 0 0.7rem 0;
    font-size: 0.84rem;
    color: #334155;
}
.u-header {
    font-weight: 700;
    color: #0f172a;
    font-size: 0.88rem;
    white-space: nowrap;
}
.u-nowrap {
    white-space: nowrap;
    font-size: 0.9rem;
}
[data-testid="stElementContainer"]:has(.compact-admin-table) ~ [data-testid="stElementContainer"] [data-testid="stHorizontalBlock"] {
    gap: 0.45rem !important;
}
[data-testid="stElementContainer"]:has(.compact-admin-table) ~ [data-testid="stElementContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] {
    gap: 0.24rem !important;
}
[data-testid="stElementContainer"]:has(.compact-admin-table) ~ [data-testid="stElementContainer"] [data-testid="stHorizontalBlock"] [data-testid="stHorizontalBlock"] button {
    padding: 0.26rem 0.2rem !important;
    min-height: 2.05rem !important;
    min-width: 2.15rem !important;
    font-size: 0.95rem !important;
    line-height: 1.1 !important;
}
.notif-card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-bottom: 0.35rem;
}
.notif-title {
    font-size: 1.05rem;
    font-weight: 800;
    color: #0f172a;
    margin: 0;
}
.notif-badge {
    display: inline-block;
    border-radius: 999px;
    padding: 0.14rem 0.62rem;
    font-size: 0.74rem;
    font-weight: 700;
    white-space: nowrap;
}
.notif-urgente     { background: #ffe3e3; color: #b91c1c; border: 1px solid #f87171; }
.notif-importante  { background: #fef3c7; color: #92400e; border: 1px solid #f59e0b; }
.notif-informativo { background: #e0f2fe; color: #0369a1; border: 1px solid #38bdf8; }
.notif-nueva       { background: #dcfce7; color: #166534; border: 1px solid #4ade80; }
.notif-leida       { background: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; }
.notif-meta {
    font-size: 0.8rem;
    color: #64748b;
    margin-bottom: 0.55rem;
}
.notif-body {
    font-size: 0.93rem;
    color: #1e293b;
    line-height: 1.5;
    background: #f8fafc;
    border-left: 3px solid #0077c2;
    border-radius: 6px;
    padding: 0.65rem 0.85rem;
    white-space: pre-wrap;
}
.ack-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    margin-top: 0.55rem;
    margin-bottom: 0.25rem;
}
.ack-ok {
    display: inline-block;
    background: #dcfce7;
    color: #166534;
    border: 1px solid #4ade80;
    border-radius: 999px;
    padding: 0.18rem 0.72rem;
    font-size: 0.78rem;
    font-weight: 700;
}
.ack-pend {
    display: inline-block;
    background: #fef9c3;
    color: #854d0e;
    border: 1px solid #facc15;
    border-radius: 999px;
    padding: 0.18rem 0.72rem;
    font-size: 0.78rem;
    font-weight: 700;
}
.ack-note {
    font-size: 0.84rem;
    color: #334155;
    background: #f0f9ff;
    border-left: 3px solid #0284c7;
    border-radius: 6px;
    padding: 0.42rem 0.75rem;
    margin-top: 0.38rem;
}
.perm-badge-ok   { background: #dcfce7; color: #166534; border: 1px solid #4ade80; }
.perm-badge-pend { background: #fef3c7; color: #92400e; border: 1px solid #f59e0b; }
.perm-badge-rej  { background: #ffe3e3; color: #b91c1c; border: 1px solid #f87171; }
.hr-card-hdr {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.45rem;
    margin-bottom: 0.55rem;
    flex-wrap: wrap;
}
.hr-sec-title {
    font-size: 0.86rem;
    font-weight: 800;
    letter-spacing: 0.04em;
    color: #334155;
    text-transform: uppercase;
}
.hr-sub-hint {
    font-size: 0.78rem;
    color: #64748b;
}
.hr-badge-new {
    display: inline-block;
    background: #ef4444;
    color: #ffffff;
    border-radius: 999px;
    padding: 0.1rem 0.52rem;
    font-size: 0.71rem;
    font-weight: 700;
}
.hr-badge-ok {
    display: inline-block;
    background: #dcfce7;
    color: #166534;
    border: 1px solid #86efac;
    border-radius: 999px;
    padding: 0.1rem 0.56rem;
    font-size: 0.72rem;
    font-weight: 700;
}
.hr-task-box {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 0.72rem 0.78rem;
    min-height: 118px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    margin-bottom: 0.4rem;
}
.hr-task-title {
    font-size: 0.87rem;
    font-weight: 700;
    color: #0f172a;
    line-height: 1.28;
    margin-top: 0.28rem;
}
.hr-task-sub {
    font-size: 0.76rem;
    color: #0f766e;
    margin-top: 0.25rem;
}
.hr-pill-bar {
    display: block;
    text-align: center;
    border-radius: 999px;
    padding: 0.22rem 0.6rem;
    font-size: 0.75rem;
    font-weight: 700;
    margin-top: 0.45rem;
}
.hr-pill-green { background: #15803d; color: #ffffff; }
.hr-pill-amber { background: #d97706; color: #ffffff; }
.hr-pill-blue  { background: #0369a1; color: #ffffff; }
.hr-pill-slate { background: #475569; color: #ffffff; }
.hr-abs-box {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 0.75rem 0.55rem;
    text-align: center;
}
.hr-abs-icon { font-size: 1.45rem; line-height: 1.1; }
.hr-abs-lbl { font-size: 0.78rem; font-weight: 700; color: #334155; margin-top: 0.25rem; }
.hr-abs-num { font-size: 1.35rem; font-weight: 800; color: #0f172a; margin: 0.12rem 0; }
.hr-abs-sub { font-size: 0.72rem; color: #64748b; }
.hr-doc-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.5rem;
    padding: 0.42rem 0.2rem;
    border-bottom: 1px solid #f1f5f9;
    font-size: 0.82rem;
}
.hr-doc-tag {
    display: inline-block;
    background: #e0f2fe;
    color: #0369a1;
    border: 1px solid #7dd3fc;
    border-radius: 5px;
    padding: 0.05rem 0.35rem;
    font-size: 0.68rem;
    font-weight: 800;
    margin-right: 0.35rem;
}
.hr-avatar-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 0.55rem 0.35rem;
    margin: 0.35rem 0 0.6rem 0;
}
.hr-avatar-item {
    text-align: center;
}
.hr-avatar-circle {
    width: 44px;
    height: 44px;
    border-radius: 50%;
    margin: 0 auto;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 800;
    font-size: 0.84rem;
    color: #ffffff;
    position: relative;
    box-shadow: 0 2px 6px rgba(15, 23, 42, 0.14);
}
.hr-status-dot {
    width: 11px;
    height: 11px;
    border-radius: 50%;
    border: 2px solid #ffffff;
    position: absolute;
    right: -1px;
    bottom: -1px;
}
.hr-avatar-name {
    font-size: 0.73rem;
    font-weight: 600;
    color: #1e293b;
    margin-top: 0.22rem;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.hr-stat-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 0.45rem;
    text-align: center;
    margin: 0.65rem 0 0.45rem 0;
}
.hr-stat-num {
    font-size: 1.55rem;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.15;
}
.hr-stat-lbl {
    font-size: 0.73rem;
    color: #64748b;
    margin-top: 0.18rem;
    line-height: 1.2;
}
.hr-contract-track {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    position: relative;
    padding: 0.5rem 0.4rem 0.25rem 0.4rem;
    margin: 0.5rem 0 0.35rem 0;
    border-bottom: 2px solid #cbd5e1;
}
.hr-contract-node {
    text-align: center;
    flex: 1;
}
.hr-contract-cnt {
    display: inline-block;
    background: #0284c7;
    color: #ffffff;
    border-radius: 999px;
    padding: 0.08rem 0.48rem;
    font-size: 0.76rem;
    font-weight: 800;
    margin-bottom: 0.2rem;
}
.hr-contract-lbl {
    font-size: 0.73rem;
    font-weight: 700;
    color: #334155;
}
.hr-feedback-box {
    background: #f8fafc;
    border-left: 3px solid #0284c7;
    border-radius: 8px;
    padding: 0.65rem 0.75rem;
    font-size: 0.83rem;
    color: #1e293b;
    min-height: 108px;
}
.hr-info-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 0.55rem 1.0rem;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 0.85rem 1.0rem;
    font-size: 0.88rem;
}
.hr-info-k { font-size: 0.74rem; color: #64748b; font-weight: 700; text-transform: uppercase; }
.hr-info-v { font-size: 0.92rem; color: #0f172a; font-weight: 600; margin-bottom: 0.25rem; }
.att-alert-banner {
    background: linear-gradient(90deg, #fff1f2 0%, #ffe4e6 100%);
    border: 1.5px solid #f43f5e;
    border-left: 6px solid #e11d48;
    border-radius: 13px;
    padding: 0.72rem 1.0rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 3px 12px rgba(225, 29, 72, 0.12);
}
.att-alert-title {
    font-size: 0.95rem;
    font-weight: 800;
    color: #9f1239;
    margin-bottom: 0.22rem;
}
.att-alert-item {
    font-size: 0.84rem;
    color: #881337;
    margin: 0.12rem 0;
}
.att-topbar {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 15px;
    padding: 0.75rem 1.05rem;
    margin-bottom: 0.65rem;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05);
}
.att-timer-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 999px;
    padding: 0.34rem 0.85rem;
    font-size: 0.9rem;
    font-weight: 800;
    color: #0f172a;
    white-space: nowrap;
}
.att-timer-sub {
    color: #64748b;
    font-weight: 600;
    font-size: 0.82rem;
}
.att-tl-wrap {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 0.8rem 0.95rem;
}
.att-tl-header {
    display: grid;
    grid-template-columns: 112px 110px 1fr;
    align-items: center;
    gap: 0.55rem;
    padding-bottom: 0.45rem;
    border-bottom: 1.5px solid #e2e8f0;
    font-size: 0.74rem;
    font-weight: 700;
    color: #64748b;
}
.att-tl-axis {
    display: flex;
    justify-content: space-between;
    font-size: 0.68rem;
    color: #94a3b8;
    padding: 0 2px;
}
.att-tl-row {
    display: grid;
    grid-template-columns: 112px 110px 1fr;
    align-items: center;
    gap: 0.55rem;
    padding: 0.46rem 0;
    border-bottom: 1px solid #f1f5f9;
    font-size: 0.82rem;
}
.att-tl-day { font-weight: 700; color: #1e293b; white-space: nowrap; }
.att-tl-hrs { font-size: 0.78rem; color: #334155; font-variant-numeric: tabular-nums; white-space: nowrap; }
.att-tl-track {
    position: relative;
    height: 12px;
    background: #f1f5f9;
    border-radius: 999px;
    overflow: hidden;
}
.att-tl-seg {
    position: absolute;
    top: 0;
    height: 100%;
    border-radius: 999px;
}
.att-seg-ord   { background: #10b981; }
.att-seg-night { background: #7c3aed; }
.att-seg-extra { background: #2563eb; }
.att-seg-break { background: #fbbf24; }
.att-seg-late  { background: #f43f5e; }
.att-mobile-card {
    background: #ffffff;
    border: 1.5px solid #dbe4ee;
    border-top: 5px solid #6366f1;
    border-radius: 18px;
    padding: 0.9rem 1.0rem;
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.06);
}
.att-mobile-bal {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 0.55rem 0.75rem;
    text-align: center;
    margin-bottom: 0.75rem;
}
.att-mobile-bal-lbl { font-size: 0.75rem; color: #64748b; font-weight: 600; }
.att-mobile-bal-val { font-size: 1.25rem; font-weight: 800; color: #0f172a; }
.att-dot-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.36rem 0.1rem;
    border-bottom: 1px dashed #e2e8f0;
    font-size: 0.82rem;
}
.att-dot {
    display: inline-block;
    width: 9px;
    height: 9px;
    border-radius: 50%;
    margin-right: 0.45rem;
}
.att-legend {
    display: flex;
    flex-wrap: wrap;
    gap: 0.9rem;
    font-size: 0.76rem;
    color: #475569;
    margin-top: 0.55rem;
}
.ops-board-scroll {
    overflow-x: auto;
    background: #ffffff;
    border: 1px solid #dbe4ee;
    border-radius: 14px;
    box-shadow: 0 3px 12px rgba(15, 23, 42, 0.05);
    margin-bottom: 0.75rem;
}
.ops-table {
    width: 100%;
    min-width: 980px;
    border-collapse: collapse;
    table-layout: fixed;
}
.ops-table th {
    background: #f8fafc;
    color: #334155;
    font-size: 0.73rem;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    padding: 0.62rem 0.45rem;
    border-bottom: 2px solid #cbd5e1;
    border-right: 1px solid #e2e8f0;
    text-align: center;
}
.ops-table th.ops-th-site {
    width: 195px;
    text-align: left;
    padding-left: 0.75rem;
}
.ops-th-today {
    background: #eff6ff !important;
    color: #1d4ed8 !important;
    border-bottom: 2.5px solid #2563eb !important;
}
.ops-table td {
    vertical-align: top;
    border-bottom: 1px solid #e2e8f0;
    border-right: 1px solid #e2e8f0;
    padding: 0.35rem 0.32rem;
    background: #f0fdf4;
}
.ops-table td.ops-site-td {
    background: #ffffff !important;
    padding: 0.58rem 0.65rem;
    width: 195px;
}
.ops-site-name {
    font-size: 0.82rem;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.2;
    margin-bottom: 0.16rem;
}
.ops-site-cli {
    font-size: 0.73rem;
    font-weight: 700;
    color: #0369a1;
    margin-bottom: 0.12rem;
}
.ops-site-addr {
    font-size: 0.70rem;
    color: #64748b;
    line-height: 1.25;
    margin-bottom: 0.2rem;
}
.ops-site-meta {
    display: inline-block;
    background: #f1f5f9;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 0.08rem 0.38rem;
    font-size: 0.67rem;
    font-weight: 700;
    color: #334155;
}
.ops-chip {
    display: block;
    border-radius: 6px;
    padding: 0.28rem 0.4rem;
    margin-bottom: 0.26rem;
    font-size: 0.72rem;
    line-height: 1.2;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
}
.ops-chip-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.2rem;
    font-weight: 800;
}
.ops-chip-sub {
    font-size: 0.66rem;
    opacity: 0.94;
    margin-top: 0.08rem;
}
.ops-st-ok    { background: #15803d; color: #ffffff; }
.ops-st-live  { background: #2563eb; color: #ffffff; }
.ops-st-prog  { background: #3b82f6; color: #ffffff; }
.ops-st-subst { background: #d97706; color: #ffffff; }
.ops-st-extra { background: #0f766e; color: #ffffff; border-left: 3px solid #fbbf24; }
.ops-st-late  { background: #dc2626; color: #ffffff; }
.ops-st-open  {
    background: #fff7ed;
    color: #9a3412;
    border: 1.5px dashed #f97316;
    font-weight: 700;
}
.ops-legend-bar {
    display: flex;
    flex-wrap: wrap;
    gap: 0.85rem;
    align-items: center;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 0.45rem 0.85rem;
    font-size: 0.76rem;
    color: #334155;
    margin-bottom: 0.85rem;
}
.ops-lswatch {
    display: inline-block;
    width: 11px;
    height: 11px;
    border-radius: 3px;
    margin-right: 0.32rem;
    vertical-align: middle;
}
.pay-kpi-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 0.95rem 1.15rem;
    display: flex;
    align-items: center;
    gap: 0.9rem;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    margin-bottom: 0.65rem;
}
.pay-kpi-icon {
    width: 48px;
    height: 48px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.3rem;
    color: #ffffff;
    flex-shrink: 0;
}
.pay-kpi-body {
    flex: 1;
    min-width: 0;
}
.pay-kpi-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem;
    margin-bottom: 0.18rem;
}
.pay-kpi-lbl {
    font-size: 0.82rem;
    font-weight: 700;
    color: #475569;
    line-height: 1.2;
}
.pay-kpi-val {
    font-size: 1.48rem;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.25;
    margin: 0.08rem 0;
    white-space: nowrap;
}
.pay-kpi-sub {
    font-size: 0.76rem;
    color: #94a3b8;
    line-height: 1.2;
}
.pay-delta-pill {
    display: inline-block;
    border-radius: 999px;
    padding: 0.12rem 0.56rem;
    font-size: 0.72rem;
    font-weight: 700;
    white-space: nowrap;
    flex-shrink: 0;
}
.pay-delta-up { background: #dcfce7; color: #15803d; border: 1px solid #86efac; }
.pay-delta-dn { background: #fee2e2; color: #b91c1c; border: 1px solid #fca5a5; }
.pay-delta-nt { background: #f1f5f9; color: #475569; border: 1px solid #cbd5e1; }
.pay-sec-title {
    font-size: 1.04rem;
    font-weight: 800;
    color: #0f172a;
}
.pay-comp-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.75rem;
    padding: 0.58rem 0.25rem;
    border-bottom: 1px solid #f1f5f9;
    font-size: 0.88rem;
}
.pay-comp-name {
    display: flex;
    align-items: center;
    color: #1e293b;
    font-weight: 600;
}
.pay-comp-vals {
    display: flex;
    align-items: center;
    gap: 0.65rem;
    white-space: nowrap;
}
.pay-comp-pct {
    display: inline-block;
    min-width: 48px;
    text-align: right;
    color: #64748b;
    font-size: 0.8rem;
    font-weight: 700;
}
.pay-comp-dot {
    display: inline-block;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    margin-right: 0.55rem;
    flex-shrink: 0;
}
.pay-stat-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0.56rem 0.25rem;
    border-bottom: 1px solid #f1f5f9;
    gap: 0.75rem;
}
.pay-stat-left {
    display: flex;
    align-items: center;
    min-width: 0;
    flex: 1;
}
.pay-stat-ico {
    width: 34px;
    height: 34px;
    border-radius: 9px;
    background: #eff6ff;
    color: #1d4ed8;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 1.0rem;
    margin-right: 0.65rem;
    flex-shrink: 0;
}
.pay-pill-paid {
    background: #dcfce7;
    color: #15803d;
    border: 1px solid #86efac;
    border-radius: 999px;
    padding: 0.16rem 0.68rem;
    font-size: 0.75rem;
    font-weight: 700;
    white-space: nowrap;
    flex-shrink: 0;
}
.pay-pill-pend {
    background: #fef3c7;
    color: #b45309;
    border: 1px solid #fcd34d;
    border-radius: 999px;
    padding: 0.16rem 0.68rem;
    font-size: 0.75rem;
    font-weight: 700;
    white-space: nowrap;
    flex-shrink: 0;
}
.pay-ring-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 0.4rem;
    text-align: center;
    margin: 0.45rem 0 0.75rem 0;
}
.pay-ring-num { font-size: 1.18rem; font-weight: 800; color: #0f172a; }
.pay-ring-lbl { font-size: 0.76rem; color: #64748b; }
.crm-kpi-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 14px;
    padding: 0.9rem 1.05rem;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.04);
    margin-bottom: 0.65rem;
}
.crm-kpi-title {
    font-size: 0.96rem;
    font-weight: 800;
    color: #1e293b;
    text-align: center;
    padding-bottom: 0.6rem;
    border-bottom: 1px solid #f1f5f9;
    margin-bottom: 0.68rem;
}
.crm-kpi-foot {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.45rem;
    flex-wrap: wrap;
}
.crm-kpi-lbl {
    font-size: 0.81rem;
    font-weight: 600;
    color: #64748b;
    white-space: nowrap;
}
.crm-pill {
    display: inline-block;
    border-radius: 7px;
    padding: 0.22rem 0.62rem;
    font-size: 0.84rem;
    font-weight: 800;
    white-space: nowrap;
}
.crm-pill-cyan   { background: #e0f7fa; color: #0284c7; border: 1px solid #bae6fd; }
.crm-pill-purple { background: #f3e8ff; color: #7c3aed; border: 1px solid #ddd6fe; }
.crm-pill-green  { background: #dcfce7; color: #15803d; border: 1px solid #bbf7d0; }
.crm-pill-red    { background: #fee2e2; color: #dc2626; border: 1px solid #fecaca; }
.crm-preview-title {
    font-size: 0.98rem;
    font-weight: 800;
    color: #1e293b;
    margin-bottom: 0.85rem;
}
.crm-bar-item {
    margin-bottom: 0.8rem;
}
.crm-bar-meta {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.35rem;
    font-size: 0.78rem;
    font-weight: 600;
    color: #334155;
    margin-bottom: 0.28rem;
}
.crm-bar-meta > span:last-child {
    white-space: nowrap;
    flex-shrink: 0;
}
.crm-bar-track {
    width: 100%;
    height: 7px;
    background: #e2e8f0;
    border-radius: 999px;
    overflow: hidden;
}
.crm-bar-fill {
    height: 100%;
    border-radius: 999px;
}
.crm-cust-sub {
    text-align: center;
    font-size: 0.86rem;
    font-weight: 700;
    color: #1e293b;
    margin-top: 0.1rem;
}
.crm-cust-divider {
    border-top: 1px solid #f1f5f9;
    margin: 0.8rem 0 0.7rem 0;
}
.crm-cust-act-lbl {
    text-align: center;
    font-size: 0.8rem;
    color: #64748b;
    font-weight: 600;
}
.crm-cust-act-val {
    text-align: center;
    font-size: 1.32rem;
    font-weight: 800;
    color: #15803d;
    margin-top: 0.15rem;
}
.crm-overdue-banner {
    background: linear-gradient(90deg, #fff1f2 0%, #fef2f2 100%);
    border: 1.5px solid #ef4444;
    border-left: 6px solid #dc2626;
    border-radius: 13px;
    padding: 0.72rem 1.0rem;
    margin-bottom: 0.85rem;
    box-shadow: 0 3px 12px rgba(220, 38, 38, 0.1);
}
.crm-overdue-title {
    font-size: 0.94rem;
    font-weight: 800;
    color: #991b1b;
    margin-bottom: 0.22rem;
}
.crm-overdue-item {
    font-size: 0.83rem;
    color: #7f1d1d;
    margin: 0.12rem 0;
}
.qb-card-hdr {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.45rem;
    margin-bottom: 0.25rem;
}
.qb-card-title {
    font-size: 0.78rem;
    font-weight: 800;
    letter-spacing: 0.05em;
    color: #334155;
    text-transform: uppercase;
}
.qb-big-val {
    font-size: 1.52rem;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.2;
    margin-top: 0.1rem;
    white-space: nowrap;
}
.qb-big-val-neg {
    color: #dc2626 !important;
}
.qb-sub {
    font-size: 0.78rem;
    color: #64748b;
    margin-bottom: 0.65rem;
}
.qb-exp-row {
    display: flex;
    align-items: flex-start;
    gap: 0.45rem;
    padding: 0.34rem 0;
    border-bottom: 1px solid #f1f5f9;
    font-size: 0.81rem;
}
.qb-exp-dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    margin-top: 5px;
    flex-shrink: 0;
}
.qb-pl-row {
    margin-bottom: 0.88rem;
}
.qb-pl-top {
    display: flex;
    justify-content: space-between;
    align-items: baseline;
    gap: 0.5rem;
    margin-bottom: 0.26rem;
}
.qb-pl-num {
    font-size: 1.02rem;
    font-weight: 800;
    color: #0f172a;
}
.qb-pl-lbl {
    font-size: 0.77rem;
    color: #64748b;
}
.qb-pl-rev {
    font-size: 0.75rem;
    font-weight: 700;
    color: #0284c7;
    white-space: nowrap;
}
.qb-pl-track {
    width: 100%;
    height: 18px;
    background: #f1f5f9;
    border-radius: 4px;
    overflow: hidden;
    display: flex;
}
.qb-pl-fill-in {
    height: 100%;
    background: #22c55e;
}
.qb-pl-hatch-in {
    height: 100%;
    background: repeating-linear-gradient(-45deg, #22c55e, #22c55e 4px, #dcfce7 4px, #dcfce7 8px);
}
.qb-pl-fill-out {
    height: 100%;
    background: #0ea5a4;
}
.qb-pl-hatch-out {
    height: 100%;
    background: repeating-linear-gradient(-45deg, #0ea5a4, #0ea5a4 4px, #ccfbf1 4px, #ccfbf1 8px);
}
.qb-inv-head {
    font-size: 0.82rem;
    color: #334155;
    margin-bottom: 0.38rem;
}
.qb-inv-split {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 0.5rem;
    margin-bottom: 0.28rem;
}
.qb-inv-num {
    font-size: 1.04rem;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.15;
}
.qb-inv-lbl {
    font-size: 0.74rem;
    color: #64748b;
}
.qb-inv-bar {
    width: 100%;
    height: 16px;
    background: #e2e8f0;
    border-radius: 4px;
    overflow: hidden;
    display: flex;
    margin-bottom: 0.92rem;
}
.qb-bank-row {
    padding: 0.58rem 0;
    border-bottom: 1px solid #e2e8f0;
}
.qb-bank-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 0.5rem;
    margin-bottom: 0.22rem;
}
.qb-bank-name {
    font-size: 0.86rem;
    font-weight: 800;
    color: #0f172a;
}
.qb-bank-badge {
    font-size: 0.73rem;
    font-weight: 700;
    color: #0284c7;
    background: #e0f2fe;
    border-radius: 999px;
    padding: 0.1rem 0.52rem;
    white-space: nowrap;
}
.qb-bank-grid {
    display: flex;
    justify-content: space-between;
    font-size: 0.78rem;
    color: #475569;
    line-height: 1.4;
}
.qb-bank-ok { color: #15803d; font-weight: 700; font-size: 0.74rem; }
.qb-bank-diff { color: #b45309; font-weight: 700; font-size: 0.74rem; }
.qb-health-strip {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-left: 5px solid #0284c7;
    border-radius: 12px;
    padding: 0.72rem 1.0rem;
    margin-top: 0.45rem;
}


</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

init_db()


def _form_rev(form_id: str) -> int:
    return int(st.session_state.get(f"_frev_{form_id}", 0))


def _reset_form_y_avisar(form_id: str, mensaje: str = "", icono: str = "✅") -> None:
    st.session_state[f"_frev_{form_id}"] = _form_rev(form_id) + 1
    if mensaje:
        st.session_state[f"_fflash_{form_id}"] = f"{icono} {mensaje}" if icono and not str(mensaje).startswith(icono) else str(mensaje)


def _mostrar_aviso_form(form_id: str) -> None:
    av = st.session_state.pop(f"_fflash_{form_id}", None)
    if av:
        st.success(av)


def _val_celda(fila, col, respaldo="—"):
    if col not in fila.index:
        return respaldo
    val = fila[col]
    if isinstance(val, pd.Series):
        val = val.dropna().iloc[0] if not val.dropna().empty else None
    if pd.isna(val) or str(val).strip() == "":
        return respaldo
    return str(val).strip()


MONEDAS_DISPONIBLES = {
    "EUR": {"simbolo": "€", "nombre": "Euro (€)", "tasa_defecto": 1.0},
    "USD": {"simbolo": "$", "nombre": "Dólar estadounidense ($)", "tasa_defecto": 1.08},
    "DOP": {"simbolo": "RD$", "nombre": "Peso dominicano (RD$)", "tasa_defecto": 64.50},
    "MXN": {"simbolo": "MX$", "nombre": "Peso mexicano (MX$)", "tasa_defecto": 21.80},
    "COP": {"simbolo": "COP$", "nombre": "Peso colombiano (COP$)", "tasa_defecto": 4750.0},
    "GBP": {"simbolo": "£", "nombre": "Libra esterlina (£)", "tasa_defecto": 0.83},
}


def tasa_par_sugerida(cod_principal: str, cod_secundaria: str) -> float:
    """Devuelve la tasa sugerida: cuántos [cod_principal] equivale 1 [cod_secundaria]."""
    t_p = float(MONEDAS_DISPONIBLES.get(cod_principal, MONEDAS_DISPONIBLES["EUR"])["tasa_defecto"])
    t_s = float(MONEDAS_DISPONIBLES.get(cod_secundaria, MONEDAS_DISPONIBLES["USD"])["tasa_defecto"])
    if t_s <= 0:
        return 1.0
    return round(t_p / t_s, 4)


def obtener_config_portal() -> dict:
    conn = get_connection()
    rows = conn.execute("SELECT clave, valor FROM configuracion_sistema").fetchall()
    conn.close()
    cfg = {r["clave"]: r["valor"] for r in rows}

    def _f(clave, default, minimo=0.0):
        try:
            v = float(cfg.get(clave, default))
            return v if v >= minimo else float(default)
        except (TypeError, ValueError):
            return float(default)

    cod_prin = cfg.get("moneda_codigo", "EUR")
    if cod_prin not in MONEDAS_DISPONIBLES:
        cod_prin = "EUR"
    tasa_base = _f("tasa_moneda", MONEDAS_DISPONIBLES[cod_prin]["tasa_defecto"], minimo=0.0001)

    sec_activa = str(cfg.get("moneda_sec_activa", "1")).strip().lower() in ("1", "true", "si", "yes")
    cod_sec = cfg.get("moneda_sec_codigo", "EUR" if cod_prin == "USD" else "USD")
    if cod_sec not in MONEDAS_DISPONIBLES or cod_sec == cod_prin:
        cod_sec = next((k for k in MONEDAS_DISPONIBLES if k != cod_prin), "USD")
    tasa_sec_def = tasa_par_sugerida(cod_prin, cod_sec)
    tasa_sec_a_prin = _f("tasa_sec_a_principal", tasa_sec_def, minimo=0.0001)

    jornada_h = _f("jornada_std", 12.0, minimo=1.0)
    factor_ex = _f("factor_extra", 1.35, minimo=1.0)
    plus_noc = _f("plus_noche", 0.25, minimo=0.0)

    tg_db = (cfg.get("telegram_bot_token") or "").strip()
    tg_tok = tg_db if tg_db else os.getenv("TELEGRAM_BOT_TOKEN", "")
    selfie_req = str(cfg.get("exigir_selfie_movil", "0")).strip().lower() in ("1", "true", "si", "yes")
    hab_desc = str(cfg.get("habilitar_descansos", "0")).strip().lower() in ("1", "true", "si", "yes")
    tol_aus = int(round(_f("tolerancia_ausencia_min", 15.0, minimo=1.0)))
    tg_chat_al = (cfg.get("telegram_chat_alertas") or "").strip()

    perfil_leg = str(cfg.get("nomina_perfil_legal", "RD" if cod_prin == "DOP" else "ES")).strip().upper()
    if perfil_leg not in ("RD", "ES", "PERSONALIZADO"):
        perfil_leg = "ES"
    pct_afp = _f("pct_ded_afp_ss", 2.87 if perfil_leg == "RD" else 6.35, minimo=0.0)
    pct_sfs = _f("pct_ded_sfs_salud", 3.04 if perfil_leg == "RD" else 0.0, minimo=0.0)
    pct_isr = _f("pct_ded_isr_irpf", 0.0 if perfil_leg == "RD" else 12.0, minimo=0.0)
    usar_esc_rd = str(cfg.get("nomina_usar_escala_isr_rd", "1" if perfil_leg == "RD" else "0")).strip().lower() in ("1", "true", "si", "yes")
    pct_otr = _f("pct_ded_otras_legales", 0.0, minimo=0.0)
    pct_pat = _f("pct_aporte_patronal", 16.29 if perfil_leg == "RD" else 30.0, minimo=0.0)

    return {
        "moneda_codigo": cod_prin,
        "tasa_moneda": tasa_base,
        "moneda_sec_activa": sec_activa,
        "moneda_sec_codigo": cod_sec,
        "tasa_sec_a_principal": tasa_sec_a_prin,
        "jornada_std": jornada_h,
        "factor_extra": factor_ex,
        "plus_noche": plus_noc,
        "telegram_bot_token": tg_tok,
        "exigir_selfie_movil": selfie_req,
        "habilitar_descansos": hab_desc,
        "tolerancia_ausencia_min": tol_aus,
        "telegram_chat_alertas": tg_chat_al,
        "nomina_perfil_legal": perfil_leg,
        "pct_ded_afp_ss": pct_afp,
        "pct_ded_sfs_salud": pct_sfs,
        "pct_ded_isr_irpf": pct_isr,
        "nomina_usar_escala_isr_rd": usar_esc_rd,
        "pct_ded_otras_legales": pct_otr,
        "pct_aporte_patronal": pct_pat,
    }


def guardar_config_deducciones_legales(
    perfil_legal: str,
    pct_afp_ss: float,
    pct_sfs_salud: float,
    pct_isr_irpf: float,
    usar_escala_isr_rd: bool,
    pct_otras_legales: float,
    pct_aporte_patronal: float,
) -> tuple:
    perf = str(perfil_legal or "ES").strip().upper()
    if perf not in ("RD", "ES", "PERSONALIZADO"):
        perf = "PERSONALIZADO"
    _upsert_config_pares([
        ("nomina_perfil_legal", perf),
        ("pct_ded_afp_ss", f"{max(0.0, float(pct_afp_ss)):.2f}"),
        ("pct_ded_sfs_salud", f"{max(0.0, float(pct_sfs_salud)):.2f}"),
        ("pct_ded_isr_irpf", f"{max(0.0, float(pct_isr_irpf)):.2f}"),
        ("nomina_usar_escala_isr_rd", "1" if usar_escala_isr_rd else "0"),
        ("pct_ded_otras_legales", f"{max(0.0, float(pct_otras_legales)):.2f}"),
        ("pct_aporte_patronal", f"{max(0.0, float(pct_aporte_patronal)):.2f}"),
    ])
    return True, f"Configuración de deducciones legales ({perf}) guardada correctamente."


def _upsert_config_pares(pares: list) -> None:
    conn = get_connection()
    conn.executemany(
        "INSERT INTO configuracion_sistema (clave, valor) VALUES (?, ?) "
        "ON CONFLICT(clave) DO UPDATE SET valor = excluded.valor",
        [(str(k), str(v)) for k, v in pares],
    )
    conn.commit()
    conn.close()


def guardar_config_nomina_monedas(
    moneda_codigo: str,
    tasa_moneda: float,
    moneda_sec_activa: bool,
    moneda_sec_codigo: str,
    tasa_sec_a_principal: float,
    jornada_std: float,
    factor_extra: float,
    plus_noche: float,
) -> tuple:
    cod_p = moneda_codigo if moneda_codigo in MONEDAS_DISPONIBLES else "EUR"
    tasa_b = float(tasa_moneda) if tasa_moneda and float(tasa_moneda) > 0 else 1.0
    cod_s = moneda_sec_codigo if moneda_sec_codigo in MONEDAS_DISPONIBLES else ("EUR" if cod_p == "USD" else "USD")
    if moneda_sec_activa and cod_s == cod_p:
        return False, "La moneda secundaria debe ser distinta a la moneda principal."
    tasa_sp = float(tasa_sec_a_principal) if tasa_sec_a_principal and float(tasa_sec_a_principal) > 0 else tasa_par_sugerida(cod_p, cod_s)
    jor = float(jornada_std)
    fex = float(factor_extra)
    pnc = float(plus_noche)
    if jor < 1.0 or jor > 24.0:
        return False, "La jornada estándar debe estar entre 1 y 24 horas."
    if fex < 1.0 or fex > 5.0:
        return False, "El multiplicador de hora extra debe estar entre 1.00 y 5.00."
    if pnc < 0.0 or pnc > 2.0:
        return False, "El plus de nocturnidad debe estar entre 0.00 y 2.00."

    _upsert_config_pares([
        ("moneda_codigo", cod_p),
        ("tasa_moneda", f"{tasa_b:.6f}".rstrip("0").rstrip(".") or "1"),
        ("moneda_sec_activa", "1" if moneda_sec_activa else "0"),
        ("moneda_sec_codigo", cod_s),
        ("tasa_sec_a_principal", f"{tasa_sp:.6f}".rstrip("0").rstrip(".") or "1"),
        ("jornada_std", f"{jor:.2f}"),
        ("factor_extra", f"{fex:.2f}"),
        ("plus_noche", f"{pnc:.2f}"),
    ])
    return True, "Monedas y parámetros de nómina guardados correctamente."


def guardar_config_operacion(
    telegram_bot_token: str,
    exigir_selfie_movil: bool,
    habilitar_descansos: bool = False,
    tolerancia_ausencia_min: int = 15,
    telegram_chat_alertas: str = "",
) -> None:
    tol_c = max(1, min(180, int(tolerancia_ausencia_min or 15)))
    _upsert_config_pares([
        ("telegram_bot_token", (telegram_bot_token or "").strip()),
        ("exigir_selfie_movil", "1" if exigir_selfie_movil else "0"),
        ("habilitar_descansos", "1" if habilitar_descansos else "0"),
        ("tolerancia_ausencia_min", str(tol_c)),
        ("telegram_chat_alertas", (telegram_chat_alertas or "").strip()),
    ])


def guardar_habilitar_descansos(activo: bool) -> None:
    _upsert_config_pares([("habilitar_descansos", "1" if activo else "0")])


MESES_ES = {
    1: "Ene", 2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dic",
}


def formatear_fecha_corta_es(dt_val) -> str:
    dt_obj = pd.to_datetime(dt_val)
    return f"{dt_obj.day:02d} {MESES_ES[dt_obj.month]} {dt_obj.year}"


def estilizar_grafica_personal(
    fig: go.Figure,
    titulo: str,
    titulo_x: str,
    titulo_y: str,
    n_categorias: int,
    con_barras: bool = True,
    titulo_y2: str = None,
) -> go.Figure:
    """Aplica contraste oscuro en ejes/etiquetas, eje X categórico limpio y esquinas redondeadas."""
    font_oscuro = dict(color="#0f172a", size=13, family="Inter, Segoe UI, Arial, sans-serif")
    eje_x_cfg = dict(
        type="category",
        title=dict(text=f"<b>{titulo_x}</b>", font=dict(color="#0f172a", size=14)),
        tickfont=dict(color="#0f172a", size=13),
        linecolor="#334155",
        linewidth=1.4,
        showgrid=False,
    )
    if n_categorias == 1:
        eje_x_cfg["range"] = [-0.75, 0.75]

    eje_y_cfg = dict(
        title=dict(text=f"<b>{titulo_y}</b>", font=dict(color="#0f172a", size=14)),
        tickfont=dict(color="#0f172a", size=13),
        linecolor="#334155",
        linewidth=1.2,
        gridcolor="#e2e8f0",
        zeroline=True,
        zerolinecolor="#94a3b8",
    )

    layout_kwargs = dict(
        title=dict(
            text=f"<b>{titulo}</b>",
            x=0.5,
            xanchor="center",
            font=dict(color="#0f172a", size=17),
        ),
        font=font_oscuro,
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        xaxis=eje_x_cfg,
        yaxis=eje_y_cfg,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5,
            font=dict(color="#0f172a", size=13),
            title=dict(text="", font=dict(color="#0f172a", size=13)),
        ),
        margin=dict(l=65, r=70 if titulo_y2 else 30, t=88, b=62),
        hoverlabel=dict(bgcolor="#0f172a", font_color="#ffffff", font_size=13),
    )

    if titulo_y2:
        layout_kwargs["yaxis2"] = dict(
            title=dict(text=f"<b>{titulo_y2}</b>", font=dict(color="#0f172a", size=14)),
            tickfont=dict(color="#0f172a", size=13),
            overlaying="y",
            side="right",
            showgrid=False,
            linecolor="#334155",
            linewidth=1.2,
            rangemode="tozero",
        )

    if con_barras:
        layout_kwargs["bargap"] = 0.42 if n_categorias <= 2 else 0.30
        layout_kwargs["bargroupgap"] = 0.12

    fig.update_layout(**layout_kwargs)

    # Redondeo superior ovalado en barras (compatible con Plotly >= 5.22 y seguro en versiones previas)
    if con_barras:
        try:
            fig.update_layout(barcornerradius=18)
        except Exception:
            try:
                fig.update_traces(selector=dict(type="bar"), marker_cornerradius=18)
            except Exception:
                pass
    return fig



def listar_tipos_infraccion():
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, nombre FROM tipos_infraccion WHERE activo = 1 ORDER BY id ASC"
    ).fetchall()
    conn.close()
    if not rows:
        return [
            {"id": None, "nombre": n}
            for n in [
                "Llegada tardía",
                "Uniforme incompleto",
                "Uso indebido del teléfono",
                "Abandono temporal de puesto",
                "Omisión de ronda",
                "Dormido en servicio",
            ]
        ]
    return [dict(r) for r in rows]


def agregar_tipo_infraccion(nombre: str):
    limpio = (nombre or "").strip()
    if len(limpio) < 3:
        return False, "Escribe un nombre de infracción de al menos 3 caracteres."
    conn = get_connection()
    existente = conn.execute(
        "SELECT id, activo FROM tipos_infraccion WHERE lower(nombre) = lower(?)",
        (limpio,),
    ).fetchone()
    if existente:
        if int(existente["activo"]) == 1:
            conn.close()
            return False, f"La infracción '{limpio}' ya existe en el catálogo."
        conn.execute(
            "UPDATE tipos_infraccion SET nombre = ?, activo = 1 WHERE id = ?",
            (limpio, existente["id"]),
        )
        conn.commit()
        conn.close()
        return True, f"Infracción '{limpio}' reactivada en el catálogo."
    conn.execute("INSERT INTO tipos_infraccion (nombre, activo) VALUES (?, 1)", (limpio,))
    conn.commit()
    conn.close()
    return True, f"Infracción '{limpio}' agregada al catálogo."


def eliminar_tipo_infraccion(tipo_id: int):
    conn = get_connection()
    conn.execute("UPDATE tipos_infraccion SET activo = 0 WHERE id = ?", (int(tipo_id),))
    conn.commit()
    conn.close()


def formatear_fecha_hora_legible(val) -> str:
    if pd.isna(val) or not str(val).strip():
        return "—"
    try:
        dt_obj = pd.to_datetime(val)
        return dt_obj.strftime("%d/%m/%Y %H:%M")
    except Exception:
        return str(val).replace("T", " ")[:16]



def editar_localidad(nombre_actual: str, nuevo_nombre: str, nueva_desc: str = ""):
    actual_c = (nombre_actual or "").strip()
    nuevo_c = (nuevo_nombre or "").strip()
    desc_c = (nueva_desc or "").strip()
    if not nuevo_c:
        return False, "El nombre de la localidad no puede estar vacío."
    actual_cf = actual_c.casefold()
    nuevo_cf = nuevo_c.casefold()
    conn = get_connection()
    filas_loc = conn.execute("SELECT id, nombre FROM localidades").fetchall()
    dup = next((r for r in filas_loc if (r["nombre"] or "").strip().casefold() == nuevo_cf and (r["nombre"] or "").strip().casefold() != actual_cf), None)
    if dup:
        conn.close()
        return False, f"Ya existe otra localidad llamada '{nuevo_c}'."

    existe_actual = next((r for r in filas_loc if (r["nombre"] or "").strip().casefold() == actual_cf), None)
    if existe_actual:
        conn.execute(
            "UPDATE localidades SET nombre = ?, descripcion = ? WHERE id = ?",
            (nuevo_c, desc_c, int(existe_actual["id"])),
        )
    else:
        conn.execute(
            "INSERT INTO localidades (nombre, descripcion) VALUES (?, ?)",
            (nuevo_c, desc_c),
        )

    if nuevo_c != actual_c:
        for rp in conn.execute("SELECT id, localidad FROM puestos_trabajo").fetchall():
            if (rp["localidad"] or "").strip().casefold() == actual_cf:
                conn.execute("UPDATE puestos_trabajo SET localidad = ? WHERE id = ?", (nuevo_c, int(rp["id"])))
        for ru in conn.execute("SELECT id, localidad_asignada FROM usuarios").fetchall():
            if (ru["localidad_asignada"] or "").strip().casefold() == actual_cf:
                conn.execute("UPDATE usuarios SET localidad_asignada = ? WHERE id = ?", (nuevo_c, int(ru["id"])))

    conn.commit()
    conn.close()
    return True, f"Localidad actualizada a '{nuevo_c}'."


def eliminar_localidad(nombre_loc: str):
    loc_c = (nombre_loc or "").strip()
    loc_cf = loc_c.casefold()
    conn = get_connection()
    puestos_match = [
        r for r in conn.execute("SELECT id, localidad FROM puestos_trabajo").fetchall()
        if (r["localidad"] or "").strip().casefold() == loc_cf
    ]
    if puestos_match:
        conn.close()
        return (
            False,
            f"No se puede borrar '{loc_c}' porque todavía tiene {len(puestos_match)} puesto(s)/garita(s) asignado(s). "
            "Cámbialos de localidad o elimínalos primero desde Control de Operaciones.",
        )

    ids_borrar = [
        int(r["id"]) for r in conn.execute("SELECT id, nombre FROM localidades").fetchall()
        if (r["nombre"] or "").strip().casefold() == loc_cf
    ]
    for lid in ids_borrar:
        conn.execute("DELETE FROM localidades WHERE id = ?", (lid,))

    for ru in conn.execute("SELECT id, localidad_asignada FROM usuarios").fetchall():
        if (ru["localidad_asignada"] or "").strip().casefold() == loc_cf:
            conn.execute("UPDATE usuarios SET localidad_asignada = 'Todas' WHERE id = ?", (int(ru["id"]),))

    conn.commit()
    conn.close()
    return True, f"Localidad '{loc_c}' eliminada correctamente."


def editar_garita(
    puesto_id: int,
    empresa_id: int,
    nombre: str,
    localidad: str,
    codigo_qr: str,
    latitud: float,
    longitud: float,
    radio_metros: float,
):
    nom_c = (nombre or "").strip()
    loc_c = (localidad or "").strip()
    qr_c = (codigo_qr or "").strip().upper()
    if not nom_c or not qr_c or not loc_c:
        return False, "Nombre, localidad y código QR son obligatorios."

    conn = get_connection()
    dup = conn.execute(
        "SELECT id FROM puestos_trabajo WHERE upper(codigo_qr) = upper(?) AND id != ?",
        (qr_c, int(puesto_id)),
    ).fetchone()
    if dup:
        conn.close()
        return False, f"Ya existe otra garita con el código '{qr_c}'."

    conn.execute("INSERT OR IGNORE INTO localidades (nombre, descripcion) VALUES (?, '')", (loc_c,))
    conn.execute(
        """
        UPDATE puestos_trabajo
        SET empresa_id = ?, nombre = ?, localidad = ?, latitud = ?, longitud = ?, radio_metros = ?, codigo_qr = ?
        WHERE id = ?
        """,
        (int(empresa_id), nom_c, loc_c, float(latitud), float(longitud), float(radio_metros), qr_c, int(puesto_id)),
    )
    conn.commit()
    conn.close()
    return True, f"Garita '{nom_c}' actualizada correctamente."


def eliminar_garita(puesto_id: int, forzar_historial: bool = False):
    conn = get_connection()
    row = conn.execute("SELECT id, nombre FROM puestos_trabajo WHERE id = ?", (int(puesto_id),)).fetchone()
    if not row:
        conn.close()
        return False, "La garita seleccionada ya no existe."

    n_fichajes = conn.execute(
        "SELECT COUNT(*) FROM fichajes WHERE puesto_id = ?",
        (int(puesto_id),),
    ).fetchone()[0]
    if n_fichajes > 0 and not forzar_historial:
        conn.close()
        return (
            False,
            f"La garita '{row['nombre']}' tiene {n_fichajes} fichaje(s) registrado(s). "
            "Marca la casilla de confirmación para borrarla junto con esos fichajes.",
        )

    conn.execute("UPDATE faltas_disciplinarias SET puesto_id = NULL WHERE puesto_id = ?", (int(puesto_id),))
    conn.execute("DELETE FROM incidencias_puesto WHERE puesto_id = ?", (int(puesto_id),))
    if n_fichajes > 0 and forzar_historial:
        conn.execute("DELETE FROM fichajes WHERE puesto_id = ?", (int(puesto_id),))
    conn.execute("DELETE FROM puestos_trabajo WHERE id = ?", (int(puesto_id),))
    conn.commit()
    conn.close()
    return True, f"Garita '{row['nombre']}' eliminada correctamente."



def cargar_actas_herramientas():
    conn = get_connection()
    df_actas = pd.read_sql_query(
        """
        SELECT a.*, e.codigo AS codigo_empleado, e.nombre AS nombre_empleado
        FROM actas_herramientas a
        JOIN empleados e ON a.empleado_id = e.id
        ORDER BY a.id DESC
        """,
        conn,
    )
    conn.close()
    return df_actas


def registrar_acta_emitida(
    codigo_acta: str,
    empleado_id: int,
    herramientas_resumen: str,
    cantidad: int,
    observaciones: str,
    registrado_por: str,
):
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO actas_herramientas
        (codigo_acta, empleado_id, fecha_emision, herramientas_resumen, cantidad_herramientas,
         observaciones, estado, registrado_por)
        VALUES (?, ?, ?, ?, ?, ?, 'PENDIENTE_FIRMA', ?)
        """,
        (
            codigo_acta.strip(),
            int(empleado_id),
            ahora_iso,
            herramientas_resumen,
            int(cantidad),
            (observaciones or "").strip(),
            registrado_por,
        ),
    )
    conn.commit()
    conn.close()


def adjuntar_constancia_firmada(
    acta_id,
    empleado_id: int,
    file_bytes: bytes,
    nombre_archivo: str,
    herramientas_resumen_fallback: str,
    cantidad_fallback: int,
    observaciones: str,
    registrado_por: str,
):
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_connection()
    if acta_id is not None:
        row = conn.execute(
            "SELECT codigo_acta, empleado_id FROM actas_herramientas WHERE id = ?",
            (int(acta_id),),
        ).fetchone()
        if not row:
            conn.close()
            return False, "El acta seleccionada ya no existe."
        cod_acta = row["codigo_acta"]
        emp_id_real = int(row["empleado_id"])
        ruta_guardada = guardar_acta_firmada(file_bytes, nombre_archivo, cod_acta, emp_id_real)
        conn.execute(
            """
            UPDATE actas_herramientas
            SET estado = 'FIRMADA',
                archivo_firmado_ruta = ?,
                archivo_firmado_nombre = ?,
                fecha_carga_firma = ?,
                observaciones = CASE WHEN TRIM(?) != '' THEN ? ELSE observaciones END,
                registrado_por = ?
            WHERE id = ?
            """,
            (ruta_guardada, nombre_archivo, ahora_iso, observaciones, observaciones.strip(), registrado_por, int(acta_id)),
        )
        conn.commit()
        conn.close()
        return True, f"Constancia firmada cargada y vinculada al acta {cod_acta}."

    cod_nuevo = f"ACTA-HER-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    ruta_guardada = guardar_acta_firmada(file_bytes, nombre_archivo, cod_nuevo, int(empleado_id))
    conn.execute(
        """
        INSERT INTO actas_herramientas
        (codigo_acta, empleado_id, fecha_emision, herramientas_resumen, cantidad_herramientas,
         observaciones, estado, archivo_firmado_ruta, archivo_firmado_nombre, fecha_carga_firma, registrado_por)
        VALUES (?, ?, ?, ?, ?, ?, 'FIRMADA', ?, ?, ?, ?)
        """,
        (
            cod_nuevo,
            int(empleado_id),
            ahora_iso,
            herramientas_resumen_fallback,
            int(cantidad_fallback),
            (observaciones or "").strip(),
            ruta_guardada,
            nombre_archivo,
            ahora_iso,
            registrado_por,
        ),
    )
    conn.commit()
    conn.close()
    return True, f"Constancia firmada registrada correctamente bajo el folio {cod_nuevo}."


def eliminar_acta_herramienta(acta_id: int):
    conn = get_connection()
    row = conn.execute("SELECT archivo_firmado_ruta FROM actas_herramientas WHERE id = ?", (int(acta_id),)).fetchone()
    if row and row["archivo_firmado_ruta"] and os.path.exists(row["archivo_firmado_ruta"]):
        try:
            os.remove(row["archivo_firmado_ruta"])
        except OSError:
            pass
    conn.execute("DELETE FROM actas_herramientas WHERE id = ?", (int(acta_id),))
    conn.commit()
    conn.close()


def _sincronizar_estado_herramienta(conn, herramienta_id: int) -> None:
    row = conn.execute(
        "SELECT cantidad_total, cantidad_mantenimiento FROM herramientas_personal WHERE id = ?",
        (int(herramienta_id),),
    ).fetchone()
    if not row:
        return
    total = max(1, int(row["cantidad_total"] or 1))
    mant = max(0, int(row["cantidad_mantenimiento"] or 0))
    asig_row = conn.execute(
        "SELECT COALESCE(SUM(cantidad), 0) AS tot_asig FROM herramientas_asignaciones WHERE herramienta_id = ?",
        (int(herramienta_id),),
    ).fetchone()
    asig = int(asig_row["tot_asig"] or 0)
    disp = max(0, total - asig - mant)

    if disp == total:
        nuevo_est = "Disponible"
    elif disp > 0:
        nuevo_est = "Parcial"
    elif asig > 0:
        nuevo_est = "Asignada"
    else:
        nuevo_est = "Mantenimiento"

    prim_asig = conn.execute(
        "SELECT empleado_id, fecha_asignacion FROM herramientas_asignaciones WHERE herramienta_id = ? ORDER BY id DESC LIMIT 1",
        (int(herramienta_id),),
    ).fetchone()
    emp_ref = prim_asig["empleado_id"] if prim_asig else None
    fec_ref = prim_asig["fecha_asignacion"] if prim_asig else None

    conn.execute(
        "UPDATE herramientas_personal SET estado = ?, empleado_id = ?, fecha_asignacion = ? WHERE id = ?",
        (nuevo_est, emp_ref, fec_ref, int(herramienta_id)),
    )


def cargar_inventario_y_asignaciones_herramientas():
    conn = get_connection()
    df_asig = pd.read_sql_query(
        """
        SELECT ha.id AS asignacion_id,
               ha.herramienta_id,
               ha.empleado_id,
               ha.cantidad,
               ha.fecha_asignacion,
               ha.notas AS notas_asignacion,
               h.codigo,
               h.nombre,
               h.categoria,
               h.marca_modelo,
               h.numero_serie,
               h.notas AS notas_herramienta,
               e.codigo AS codigo_empleado,
               e.nombre AS nombre_empleado
        FROM herramientas_asignaciones ha
        JOIN herramientas_personal h ON ha.herramienta_id = h.id
        JOIN empleados e ON ha.empleado_id = e.id
        WHERE ha.cantidad > 0
        ORDER BY e.nombre, h.codigo
        """,
        conn,
    )
    df_inv = pd.read_sql_query(
        """
        SELECT h.id,
               h.codigo,
               h.nombre,
               h.categoria,
               h.marca_modelo,
               h.numero_serie,
               COALESCE(h.cantidad_total, 1) AS cantidad_total,
               COALESCE(h.cantidad_mantenimiento, 0) AS cantidad_mantenimiento,
               COALESCE((SELECT SUM(ha.cantidad) FROM herramientas_asignaciones ha WHERE ha.herramienta_id = h.id), 0) AS cantidad_asignada,
               h.estado,
               h.notas
        FROM herramientas_personal h
        ORDER BY h.codigo
        """,
        conn,
    )
    conn.close()

    if not df_inv.empty:
        df_inv["cantidad_total"] = df_inv["cantidad_total"].astype(int)
        df_inv["cantidad_mantenimiento"] = df_inv["cantidad_mantenimiento"].astype(int)
        df_inv["cantidad_asignada"] = df_inv["cantidad_asignada"].astype(int)
        df_inv["cantidad_disponible"] = (
            df_inv["cantidad_total"] - df_inv["cantidad_asignada"] - df_inv["cantidad_mantenimiento"]
        ).clip(lower=0)

        def _estado_calc(r):
            if r["cantidad_disponible"] == r["cantidad_total"]:
                return "Disponible"
            if r["cantidad_disponible"] > 0:
                return "Parcial"
            if r["cantidad_asignada"] > 0:
                return "Asignada"
            return "Mantenimiento"

        df_inv["estado"] = df_inv.apply(_estado_calc, axis=1)

        if not df_asig.empty:
            resumen_map = {}
            for _, ra in df_asig.iterrows():
                hid_r = int(ra["herramienta_id"])
                resumen_map.setdefault(hid_r, []).append(
                    f"{ra['nombre_empleado']} ({int(ra['cantidad'])})"
                )
            resumen_str_map = {k: ", ".join(v) for k, v in resumen_map.items()}
            df_inv["asignado_resumen"] = df_inv["id"].map(resumen_str_map).fillna("Sin asignar")
        else:
            df_inv["asignado_resumen"] = "Sin asignar"
    else:
        df_inv["cantidad_disponible"] = pd.Series(dtype=int)
        df_inv["asignado_resumen"] = pd.Series(dtype=str)

    return df_inv, df_asig


def asignar_herramienta_cantidad(herramienta_id: int, empleado_id: int, cantidad: int, notas: str = ""):
    cant = int(cantidad)
    if cant < 1:
        return False, "La cantidad a asignar debe ser al menos 1."
    conn = get_connection()
    row = conn.execute(
        "SELECT codigo, nombre, cantidad_total, cantidad_mantenimiento FROM herramientas_personal WHERE id = ?",
        (int(herramienta_id),),
    ).fetchone()
    if not row:
        conn.close()
        return False, "La herramienta seleccionada no existe."
    asig_act = int(
        conn.execute(
            "SELECT COALESCE(SUM(cantidad), 0) FROM herramientas_asignaciones WHERE herramienta_id = ?",
            (int(herramienta_id),),
        ).fetchone()[0]
        or 0
    )
    disp = int(row["cantidad_total"]) - asig_act - int(row["cantidad_mantenimiento"])
    if cant > disp:
        conn.close()
        return False, f"Stock insuficiente: solo hay {max(0, disp)} unidad(es) disponible(s) de '{row['nombre']}'."

    hoy = date.today().isoformat()
    nota_c = (notas or "").strip()
    ex = conn.execute(
        "SELECT id, cantidad FROM herramientas_asignaciones WHERE herramienta_id = ? AND empleado_id = ?",
        (int(herramienta_id), int(empleado_id)),
    ).fetchone()
    if ex:
        conn.execute(
            """
            UPDATE herramientas_asignaciones
            SET cantidad = cantidad + ?,
                fecha_asignacion = ?,
                notas = CASE WHEN TRIM(?) != '' THEN ? ELSE notas END
            WHERE id = ?
            """,
            (cant, hoy, nota_c, nota_c, ex["id"]),
        )
    else:
        conn.execute(
            """
            INSERT INTO herramientas_asignaciones (herramienta_id, empleado_id, cantidad, fecha_asignacion, notas)
            VALUES (?, ?, ?, ?, ?)
            """,
            (int(herramienta_id), int(empleado_id), cant, hoy, nota_c),
        )
    _sincronizar_estado_herramienta(conn, herramienta_id)
    conn.commit()
    conn.close()
    return True, f"Se asignaron {cant} unidad(es) de {row['codigo']} — {row['nombre']}."


def devolver_herramienta_cantidad(herramienta_id: int, empleado_id: int, cantidad: int):
    cant = int(cantidad)
    if cant < 1:
        return False, "La cantidad a devolver debe ser al menos 1."
    conn = get_connection()
    ex = conn.execute(
        "SELECT id, cantidad FROM herramientas_asignaciones WHERE herramienta_id = ? AND empleado_id = ?",
        (int(herramienta_id), int(empleado_id)),
    ).fetchone()
    if not ex or int(ex["cantidad"]) <= 0:
        conn.close()
        return False, "Este vigilante no tiene unidades asignadas de esa herramienta."

    tiene = int(ex["cantidad"])
    if cant > tiene:
        conn.close()
        return False, f"El vigilante solo tiene {tiene} unidad(es) asignada(s) de esta herramienta."

    if cant == tiene:
        conn.execute("DELETE FROM herramientas_asignaciones WHERE id = ?", (ex["id"],))
    else:
        conn.execute("UPDATE herramientas_asignaciones SET cantidad = cantidad - ? WHERE id = ?", (cant, ex["id"]))
    _sincronizar_estado_herramienta(conn, herramienta_id)
    conn.commit()
    conn.close()
    return True, f"Se devolvieron {cant} unidad(es) al almacén."


def mover_mantenimiento_herramienta(herramienta_id: int, cantidad: int, enviar: bool = True):
    cant = int(cantidad)
    if cant < 1:
        return False, "La cantidad debe ser al menos 1."
    conn = get_connection()
    row = conn.execute(
        "SELECT nombre, cantidad_total, cantidad_mantenimiento FROM herramientas_personal WHERE id = ?",
        (int(herramienta_id),),
    ).fetchone()
    if not row:
        conn.close()
        return False, "La herramienta no existe."
    asig_act = int(
        conn.execute(
            "SELECT COALESCE(SUM(cantidad), 0) FROM herramientas_asignaciones WHERE herramienta_id = ?",
            (int(herramienta_id),),
        ).fetchone()[0]
        or 0
    )
    mant_act = int(row["cantidad_mantenimiento"] or 0)
    disp = int(row["cantidad_total"]) - asig_act - mant_act

    if enviar:
        if cant > disp:
            conn.close()
            return False, f"Solo hay {max(0, disp)} unidad(es) disponible(s) en almacén para enviar a mantenimiento."
        conn.execute(
            "UPDATE herramientas_personal SET cantidad_mantenimiento = cantidad_mantenimiento + ? WHERE id = ?",
            (cant, int(herramienta_id)),
        )
        msg = f"Se enviaron {cant} unidad(es) de '{row['nombre']}' a mantenimiento."
    else:
        if cant > mant_act:
            conn.close()
            return False, f"Solo hay {mant_act} unidad(es) en mantenimiento."
        conn.execute(
            "UPDATE herramientas_personal SET cantidad_mantenimiento = cantidad_mantenimiento - ? WHERE id = ?",
            (cant, int(herramienta_id)),
        )
        msg = f"Se reincorporaron {cant} unidad(es) de '{row['nombre']}' al stock disponible."

    _sincronizar_estado_herramienta(conn, herramienta_id)
    conn.commit()
    conn.close()
    return True, msg


def ajustar_stock_total_herramienta(herramienta_id: int, nuevo_total: int):
    nuevo_t = int(nuevo_total)
    if nuevo_t < 1:
        return False, "El stock total debe ser al menos 1."
    conn = get_connection()
    row = conn.execute(
        "SELECT nombre, cantidad_mantenimiento FROM herramientas_personal WHERE id = ?",
        (int(herramienta_id),),
    ).fetchone()
    if not row:
        conn.close()
        return False, "La herramienta no existe."
    asig_act = int(
        conn.execute(
            "SELECT COALESCE(SUM(cantidad), 0) FROM herramientas_asignaciones WHERE herramienta_id = ?",
            (int(herramienta_id),),
        ).fetchone()[0]
        or 0
    )
    mant_act = int(row["cantidad_mantenimiento"] or 0)
    minimo = asig_act + mant_act
    if nuevo_t < minimo:
        conn.close()
        return (
            False,
            f"No puedes bajar el stock total a {nuevo_t} porque ya hay {asig_act} asignada(s) y {mant_act} en mantenimiento (mínimo permitido: {minimo}).",
        )
    conn.execute(
        "UPDATE herramientas_personal SET cantidad_total = ? WHERE id = ?",
        (nuevo_t, int(herramienta_id)),
    )
    _sincronizar_estado_herramienta(conn, herramienta_id)
    conn.commit()
    conn.close()
    return True, f"Stock total de '{row['nombre']}' actualizado a {nuevo_t} unidad(es)."




def cargar_notificaciones_generales():
    conn = get_connection()
    df_ng = pd.read_sql_query(
        """
        SELECT ng.*,
               e.codigo AS codigo_empleado_destino,
               e.nombre AS nombre_empleado_destino,
               (SELECT COUNT(*) FROM notificaciones_lecturas nl WHERE nl.notificacion_id = ng.id) AS total_lecturas
        FROM notificaciones_generales ng
        LEFT JOIN empleados e ON ng.empleado_destino_id = e.id
        WHERE ng.activo = 1
        ORDER BY ng.id DESC
        """,
        conn,
    )
    conn.close()
    return df_ng


def crear_notificacion_general(
    titulo: str,
    mensaje: str,
    prioridad: str,
    alcance: str,
    localidad_destino: str,
    empleado_destino_id,
    usuario_remitente: dict,
):
    titulo_c = (titulo or "").strip()
    mensaje_c = (mensaje or "").strip()
    if len(titulo_c) < 3:
        return False, "Escribe un asunto o título de al menos 3 caracteres."
    if len(mensaje_c) < 5:
        return False, "Redacta el contenido de la notificación antes de enviar."
    if alcance == "VIGILANTE" and empleado_destino_id is None:
        return False, "Selecciona el vigilante destinatario."

    ahora_iso = datetime.now().isoformat(timespec="seconds")
    rol_legible = {
        "ADMIN": "Administrador Principal",
        "ADMIN_INTERNO": "Administrador Interno",
        "SUPERVISOR": "Supervisor",
        "CONTABLE": "Contabilidad",
    }.get(usuario_remitente.get("rol", ""), usuario_remitente.get("rol", "Administración"))

    conn = get_connection()
    conn.execute(
        """
        INSERT INTO notificaciones_generales
        (titulo, mensaje, prioridad, alcance, localidad_destino, empleado_destino_id,
         remitente_usuario_id, remitente_nombre, remitente_rol, fecha_envio, activo)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """,
        (
            titulo_c,
            mensaje_c,
            prioridad or "Informativo",
            alcance,
            localidad_destino if alcance == "LOCALIDAD" else "Todas",
            int(empleado_destino_id) if (alcance == "VIGILANTE" and empleado_destino_id is not None) else None,
            int(usuario_remitente["id"]) if usuario_remitente.get("id") is not None else None,
            usuario_remitente.get("nombre_completo") or usuario_remitente.get("username") or "Administración",
            rol_legible,
            ahora_iso,
        ),
    )
    conn.commit()
    conn.close()
    return True, "Notificación enviada correctamente a los vigilantes."


def obtener_ids_notificaciones_leidas(usuario_id: int) -> set:
    conn = get_connection()
    rows = conn.execute(
        "SELECT notificacion_id FROM notificaciones_lecturas WHERE usuario_id = ?",
        (int(usuario_id),),
    ).fetchall()
    conn.close()
    return {int(r["notificacion_id"]) for r in rows}


def marcar_notificacion_leida(notificacion_id: int, usuario_id: int) -> None:
    conn = get_connection()
    conn.execute(
        """
        INSERT OR IGNORE INTO notificaciones_lecturas (notificacion_id, usuario_id, fecha_lectura)
        VALUES (?, ?, ?)
        """,
        (int(notificacion_id), int(usuario_id), datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    conn.close()


def marcar_varias_notificaciones_leidas(notificacion_ids: list, usuario_id: int) -> None:
    if not notificacion_ids:
        return
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_connection()
    conn.executemany(
        """
        INSERT OR IGNORE INTO notificaciones_lecturas (notificacion_id, usuario_id, fecha_lectura)
        VALUES (?, ?, ?)
        """,
        [(int(nid), int(usuario_id), ahora_iso) for nid in notificacion_ids],
    )
    conn.commit()
    conn.close()


def eliminar_notificacion_general(notificacion_id: int) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM notificaciones_generales WHERE id = ?", (int(notificacion_id),))
    conn.commit()
    conn.close()


def filtrar_notificaciones_para_vigilante(df_ng: pd.DataFrame, empleado_id, localidad_usuario: str) -> pd.DataFrame:
    if df_ng.empty:
        return df_ng.copy()
    loc_u = (localidad_usuario or "Todas").strip().lower()

    def _aplica(r):
        alc = str(r.get("alcance") or "TODOS").upper()
        if alc == "TODOS":
            return True
        if alc == "LOCALIDAD":
            loc_dest = str(r.get("localidad_destino") or "Todas").strip().lower()
            return loc_dest == "todas" or loc_u == "todas" or loc_dest == loc_u
        if alc == "VIGILANTE":
            emp_dest = r.get("empleado_destino_id")
            return pd.notna(emp_dest) and empleado_id is not None and int(emp_dest) == int(empleado_id)
        return True

    mask = df_ng.apply(_aplica, axis=1)
    return df_ng[mask].copy()



CATEGORIAS_INCIDENCIA = [
    "Seguridad / Acceso no autorizado",
    "Falla de Equipo / Infraestructura",
    "Novedad de Turno / Relevo",
    "Incidente con Terceros / Visitantes",
    "Emergencia / Riesgo en Instalaciones",
    "Falla de Energía / Alarma / Cámaras",
    "Otro",
]

TIPOS_PERMISO_AUSENCIA = [
    "Vacaciones",
    "Permiso personal",
    "Licencia médica",
    "Licencia por maternidad / paternidad",
    "Permiso por duelo / familiar",
    "Asuntos propios",
    "Permiso sin goce de sueldo",
    "Formación / Examen",
    "Descanso compensatorio",
    "Baja / Incapacidad temporal",
    "Otro",
]


def guardar_evidencia_incidencia(file_bytes: bytes, nombre_original: str, empleado_id: int) -> str:
    carpeta = os.path.join("data", "incidencias")
    os.makedirs(carpeta, exist_ok=True)
    _, ext = os.path.splitext(nombre_original or "")
    ext_limpia = ext.lower() if ext.lower() in (".jpg", ".jpeg", ".png", ".pdf") else ".jpg"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta = os.path.join(carpeta, f"inc_emp{int(empleado_id)}_{ts}{ext_limpia}")
    with open(ruta, "wb") as f:
        f.write(file_bytes)
    return ruta


def cargar_incidencias_puesto():
    conn = get_connection()
    df_inc = pd.read_sql_query(
        """
        SELECT i.*,
               e.codigo AS codigo_empleado,
               e.nombre AS nombre_empleado,
               p.nombre AS puesto_nombre,
               p.localidad AS localidad
        FROM incidencias_puesto i
        JOIN empleados e ON i.empleado_id = e.id
        JOIN puestos_trabajo p ON i.puesto_id = p.id
        ORDER BY i.id DESC
        """,
        conn,
    )
    conn.close()
    return df_inc


def crear_incidencia_puesto(
    empleado_id: int,
    usuario_reporta_id,
    puesto_id: int,
    fecha_incidencia_iso: str,
    categoria: str,
    gravedad: str,
    titulo: str,
    descripcion: str,
    evidencia_bytes=None,
    evidencia_nombre: str = "",
):
    titulo_c = (titulo or "").strip()
    desc_c = (descripcion or "").strip()
    if len(titulo_c) < 3:
        return False, "Escribe un título o resumen breve de al menos 3 caracteres."
    if len(desc_c) < 5:
        return False, "Describe lo ocurrido en el puesto de trabajo."

    ruta_ev = None
    if evidencia_bytes:
        ruta_ev = guardar_evidencia_incidencia(evidencia_bytes, evidencia_nombre, empleado_id)

    ahora_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO incidencias_puesto
        (empleado_id, usuario_reporta_id, puesto_id, fecha_incidencia, fecha_reporte,
         categoria, gravedad, titulo, descripcion, evidencia_ruta, estado)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'ABIERTA')
        """,
        (
            int(empleado_id),
            int(usuario_reporta_id) if usuario_reporta_id is not None else None,
            int(puesto_id),
            fecha_incidencia_iso,
            ahora_iso,
            categoria,
            gravedad,
            titulo_c,
            desc_c,
            ruta_ev,
        ),
    )
    conn.commit()
    conn.close()
    return True, "Incidencia enviada correctamente a Supervisión y Administración Interna."


def confirmar_recepcion_incidencia(
    incidencia_id: int,
    usuario_actor: dict,
    canal_rol: str,
    nota: str = "",
    nuevo_estado: str = None,
):
    """
    Registra el acuse de recibo por parte de SUPERVISOR o ADMIN_INTERNO,
    preservando la fecha del primer acuse y registrando automáticamente `fecha_resolucion`
    cuando la incidencia pasa a estado RESUELTA.
    """
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    nombre_act = usuario_actor.get("nombre_completo") or usuario_actor.get("username") or "Responsable"
    uid_act = int(usuario_actor["id"]) if usuario_actor.get("id") is not None else None
    nota_c = (nota or "").strip()

    conn = get_connection()
    row = conn.execute(
        "SELECT estado, fecha_resolucion FROM incidencias_puesto WHERE id = ?",
        (int(incidencia_id),),
    ).fetchone()
    if not row:
        conn.close()
        return False, "La incidencia ya no existe."

    estado_final = nuevo_estado if nuevo_estado in ("ABIERTA", "EN_REVISION", "RESUELTA") else (
        "EN_REVISION" if row["estado"] == "ABIERTA" else row["estado"]
    )
    if estado_final == "RESUELTA":
        fecha_res_final = row["fecha_resolucion"] if (row["fecha_resolucion"] and str(row["fecha_resolucion"]).strip()) else ahora_iso
    else:
        fecha_res_final = None

    if canal_rol == "SUPERVISOR":
        conn.execute(
            """
            UPDATE incidencias_puesto
            SET recibido_supervisor = 1,
                supervisor_usuario_id = COALESCE(supervisor_usuario_id, ?),
                supervisor_nombre = COALESCE(NULLIF(TRIM(supervisor_nombre), ''), ?),
                supervisor_fecha = COALESCE(NULLIF(TRIM(supervisor_fecha), ''), ?),
                supervisor_nota = CASE WHEN TRIM(?) != '' THEN ? ELSE supervisor_nota END,
                estado = ?,
                fecha_resolucion = ?
            WHERE id = ?
            """,
            (uid_act, nombre_act, ahora_iso, nota_c, nota_c, estado_final, fecha_res_final, int(incidencia_id)),
        )
        etq = "Supervisión"
    else:
        conn.execute(
            """
            UPDATE incidencias_puesto
            SET recibido_admin_interno = 1,
                admin_interno_usuario_id = COALESCE(admin_interno_usuario_id, ?),
                admin_interno_nombre = COALESCE(NULLIF(TRIM(admin_interno_nombre), ''), ?),
                admin_interno_fecha = COALESCE(NULLIF(TRIM(admin_interno_fecha), ''), ?),
                admin_interno_nota = CASE WHEN TRIM(?) != '' THEN ? ELSE admin_interno_nota END,
                estado = ?,
                fecha_resolucion = ?
            WHERE id = ?
            """,
            (uid_act, nombre_act, ahora_iso, nota_c, nota_c, estado_final, fecha_res_final, int(incidencia_id)),
        )
        etq = "Administración Interna"

    conn.commit()
    conn.close()
    return True, f"Recepción confirmada ({etq}) y visible ahora para el vigilante."


def actualizar_estado_incidencia(incidencia_id: int, nuevo_estado: str):
    if nuevo_estado not in ("ABIERTA", "EN_REVISION", "RESUELTA"):
        return
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_connection()
    if nuevo_estado == "RESUELTA":
        conn.execute(
            """
            UPDATE incidencias_puesto
            SET estado = ?,
                fecha_resolucion = COALESCE(NULLIF(TRIM(fecha_resolucion), ''), ?)
            WHERE id = ?
            """,
            (nuevo_estado, ahora_iso, int(incidencia_id)),
        )
    else:
        conn.execute(
            "UPDATE incidencias_puesto SET estado = ?, fecha_resolucion = NULL WHERE id = ?",
            (nuevo_estado, int(incidencia_id)),
        )
    conn.commit()
    conn.close()


def eliminar_incidencia_puesto(incidencia_id: int):
    conn = get_connection()
    row = conn.execute("SELECT evidencia_ruta FROM incidencias_puesto WHERE id = ?", (int(incidencia_id),)).fetchone()
    if row and row["evidencia_ruta"] and os.path.exists(row["evidencia_ruta"]):
        try:
            os.remove(row["evidencia_ruta"])
        except OSError:
            pass
    conn.execute("DELETE FROM incidencias_puesto WHERE id = ?", (int(incidencia_id),))
    conn.commit()
    conn.close()


def cargar_permisos_ausencias():
    conn = get_connection()
    df_pa = pd.read_sql_query(
        """
        SELECT pa.*,
               e.codigo AS codigo_empleado,
               e.nombre AS nombre_empleado,
               e.telefono AS telefono_empleado
        FROM permisos_ausencias pa
        JOIN empleados e ON pa.empleado_id = e.id
        ORDER BY pa.id DESC
        """,
        conn,
    )
    conn.close()
    return df_pa


def crear_solicitud_permiso(
    empleado_id: int,
    solicitado_por_usuario_id,
    tipo_permiso: str,
    fecha_inicio: date,
    fecha_fin: date,
    motivo: str,
):
    if fecha_fin < fecha_inicio:
        return False, "La fecha de finalización no puede ser anterior a la fecha de inicio."
    dias = int((fecha_fin - fecha_inicio).days) + 1
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO permisos_ausencias
        (empleado_id, solicitado_por_usuario_id, tipo_permiso, fecha_inicio, fecha_fin,
         dias_totales, motivo, origen, estado, fecha_solicitud)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'SOLICITUD_VIGILANTE', 'PENDIENTE', ?)
        """,
        (
            int(empleado_id),
            int(solicitado_por_usuario_id) if solicitado_por_usuario_id is not None else None,
            tipo_permiso,
            fecha_inicio.isoformat(),
            fecha_fin.isoformat(),
            dias,
            (motivo or "").strip() or "Sin observaciones adicionales.",
            ahora_iso,
        ),
    )
    conn.commit()
    conn.close()
    return True, f"Solicitud de '{tipo_permiso}' enviada ({dias} día(s): {fecha_inicio.strftime('%d/%m/%Y')} al {fecha_fin.strftime('%d/%m/%Y')})."


def registrar_ausencia_directa(
    empleado_id: int,
    tipo_permiso: str,
    fecha_inicio: date,
    fecha_fin: date,
    motivo: str,
    usuario_actor: dict,
):
    if fecha_fin < fecha_inicio:
        return False, "La fecha de finalización no puede ser anterior a la fecha de inicio."
    dias = int((fecha_fin - fecha_inicio).days) + 1
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    rol_leg = {
        "ADMIN": "Administrador Principal",
        "ADMIN_INTERNO": "Administrador Interno",
        "SUPERVISOR": "Supervisor",
    }.get(usuario_actor.get("rol", ""), usuario_actor.get("rol", "Supervisor"))
    nom_act = usuario_actor.get("nombre_completo") or usuario_actor.get("username") or "Supervisor"
    uid_act = int(usuario_actor["id"]) if usuario_actor.get("id") is not None else None

    conn = get_connection()
    conn.execute(
        """
        INSERT INTO permisos_ausencias
        (empleado_id, solicitado_por_usuario_id, tipo_permiso, fecha_inicio, fecha_fin,
         dias_totales, motivo, origen, estado, fecha_solicitud,
         revisado_por_usuario_id, revisado_por_nombre, revisado_por_rol, fecha_revision, comentario_revision)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'ASIGNACION_DIRECTA', 'APROBADO', ?, ?, ?, ?, ?, ?)
        """,
        (
            int(empleado_id),
            uid_act,
            tipo_permiso,
            fecha_inicio.isoformat(),
            fecha_fin.isoformat(),
            dias,
            (motivo or "").strip() or "Registrado por supervisión/administración.",
            ahora_iso,
            uid_act,
            nom_act,
            rol_leg,
            ahora_iso,
            "Asignado directamente en planificación de disponibilidad.",
        ),
    )
    conn.commit()
    conn.close()
    return True, f"Registro guardado: '{tipo_permiso}' ({dias} día(s), del {fecha_inicio.strftime('%d/%m/%Y')} al {fecha_fin.strftime('%d/%m/%Y')})."


def resolver_solicitud_permiso(
    permiso_id: int,
    nuevo_estado: str,
    comentario: str,
    usuario_actor: dict,
):
    if nuevo_estado not in ("APROBADO", "RECHAZADO", "CANCELADO"):
        return False, "Estado de resolución no válido."
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    rol_leg = {
        "ADMIN": "Administrador Principal",
        "ADMIN_INTERNO": "Administrador Interno",
        "SUPERVISOR": "Supervisor",
    }.get(usuario_actor.get("rol", ""), usuario_actor.get("rol", "Supervisor"))
    nom_act = usuario_actor.get("nombre_completo") or usuario_actor.get("username") or "Supervisor"
    uid_act = int(usuario_actor["id"]) if usuario_actor.get("id") is not None else None

    conn = get_connection()
    conn.execute(
        """
        UPDATE permisos_ausencias
        SET estado = ?,
            revisado_por_usuario_id = ?,
            revisado_por_nombre = ?,
            revisado_por_rol = ?,
            fecha_revision = ?,
            comentario_revision = ?
        WHERE id = ?
        """,
        (nuevo_estado, uid_act, nom_act, rol_leg, ahora_iso, (comentario or "").strip(), int(permiso_id)),
    )
    conn.commit()
    conn.close()
    return True, f"Solicitud marcada como {nuevo_estado}."


def eliminar_permiso_ausencia(permiso_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM permisos_ausencias WHERE id = ?", (int(permiso_id),))
    conn.commit()
    conn.close()


def calcular_disponibilidad_rango(
    empleados_df_in: pd.DataFrame,
    permisos_df_in: pd.DataFrame,
    fecha_desde: date,
    fecha_hasta: date,
):
    """
    Devuelve (disponibles_df, ausentes_df, solapamientos_df) para el rango [fecha_desde, fecha_hasta].
    Un vigilante se considera NO disponible en ese rango si tiene al menos un permiso/vacación/licencia
    con estado APROBADO cuyo intervalo [fecha_inicio, fecha_fin] se solapa con [fecha_desde, fecha_hasta].
    """
    if empleados_df_in.empty:
        return empleados_df_in.copy(), pd.DataFrame(), pd.DataFrame()

    if permisos_df_in.empty:
        return empleados_df_in.copy(), pd.DataFrame(), pd.DataFrame()

    aprobados = permisos_df_in[permisos_df_in["estado"] == "APROBADO"].copy()
    if aprobados.empty:
        return empleados_df_in.copy(), pd.DataFrame(), pd.DataFrame()

    aprobados["_fi"] = pd.to_datetime(aprobados["fecha_inicio"]).dt.date
    aprobados["_ff"] = pd.to_datetime(aprobados["fecha_fin"]).dt.date
    solap = aprobados[(aprobados["_fi"] <= fecha_hasta) & (aprobados["_ff"] >= fecha_desde)].copy()

    ids_ausentes = set(solap["empleado_id"].astype(int).tolist()) if not solap.empty else set()
    disponibles_df = empleados_df_in[~empleados_df_in["id"].isin(ids_ausentes)].copy()

    if solap.empty:
        return disponibles_df, pd.DataFrame(), solap

    resumen_aus = []
    for eid in sorted(ids_ausentes):
        emp_m = empleados_df_in[empleados_df_in["id"] == eid]
        if emp_m.empty:
            continue
        er = emp_m.iloc[0]
        sub_s = solap[solap["empleado_id"] == eid].sort_values("_fi")
        tipos_txt = ", ".join(pd.unique(sub_s["tipo_permiso"]))
        rangos_txt = " | ".join(
            f"{r['_fi'].strftime('%d/%m/%Y')}–{r['_ff'].strftime('%d/%m/%Y')} ({r['tipo_permiso']})"
            for _, r in sub_s.iterrows()
        )
        resumen_aus.append(
            {
                "empleado_id": eid,
                "Código": er["codigo"],
                "Vigilante": er["nombre"],
                "Motivo / Estado": tipos_txt,
                "Período de Ausencia": rangos_txt,
                "Teléfono": er.get("telefono") or "—",
            }
        )

    ausentes_df = pd.DataFrame(resumen_aus)
    return disponibles_df, ausentes_df, solap




def calcular_metricas_trazabilidad_incidencias(df_inc: pd.DataFrame) -> dict:
    """
    Calcula tiempos medios de confirmación y cierre (en horas) y clasifica cada incidencia
    en su etapa de trazabilidad: Resuelta, Confirmada (Ambos), Parcial (1 rol), Sin confirmar.
    """
    if df_inc.empty:
        return {
            "df": df_inc.copy(),
            "horas_sup_prom": None,
            "horas_adm_prom": None,
            "horas_cierre_prom": None,
            "pct_sup": 0.0,
            "pct_adm": 0.0,
        }

    df = df_inc.copy()
    dt_rep = pd.to_datetime(df["fecha_reporte"], errors="coerce")
    dt_sup = pd.to_datetime(df["supervisor_fecha"], errors="coerce") if "supervisor_fecha" in df.columns else pd.Series(pd.NaT, index=df.index)
    dt_adm = pd.to_datetime(df["admin_interno_fecha"], errors="coerce") if "admin_interno_fecha" in df.columns else pd.Series(pd.NaT, index=df.index)
    dt_res = pd.to_datetime(df["fecha_resolucion"], errors="coerce") if "fecha_resolucion" in df.columns else pd.Series(pd.NaT, index=df.index)

    df["horas_acuse_sup"] = ((dt_sup - dt_rep).dt.total_seconds() / 3600.0).clip(lower=0.0)
    df["horas_acuse_adm"] = ((dt_adm - dt_rep).dt.total_seconds() / 3600.0).clip(lower=0.0)
    df["horas_cierre"] = ((dt_res - dt_rep).dt.total_seconds() / 3600.0).clip(lower=0.0)

    def _etapa(r):
        if str(r.get("estado") or "").upper() == "RESUELTA":
            return "✅ Resuelta"
        s_ok = int(r.get("recibido_supervisor") or 0) == 1
        a_ok = int(r.get("recibido_admin_interno") or 0) == 1
        if s_ok and a_ok:
            return "🟢 Confirmada (Ambos)"
        if s_ok or a_ok:
            return "🟡 Parcial (1 rol)"
        return "🔴 Sin confirmar"

    df["etapa_traza"] = df.apply(_etapa, axis=1)

    sup_valid = df.loc[df["recibido_supervisor"] == 1, "horas_acuse_sup"].dropna()
    adm_valid = df.loc[df["recibido_admin_interno"] == 1, "horas_acuse_adm"].dropna()
    res_valid = df.loc[df["estado"] == "RESUELTA", "horas_cierre"].dropna()

    n_tot = len(df)
    return {
        "df": df,
        "horas_sup_prom": round(float(sup_valid.mean()), 2) if not sup_valid.empty else None,
        "horas_adm_prom": round(float(adm_valid.mean()), 2) if not adm_valid.empty else None,
        "horas_cierre_prom": round(float(res_valid.mean()), 2) if not res_valid.empty else None,
        "pct_sup": round(float((df["recibido_supervisor"] == 1).sum()) / n_tot * 100.0, 1) if n_tot else 0.0,
        "pct_adm": round(float((df["recibido_admin_interno"] == 1).sum()) / n_tot * 100.0, 1) if n_tot else 0.0,
    }


def calcular_cobertura_diaria(
    empleados_df_in: pd.DataFrame,
    permisos_df_in: pd.DataFrame,
    fecha_desde: date,
    fecha_hasta: date,
) -> pd.DataFrame:
    """
    Construye una serie diaria [fecha_desde .. fecha_hasta] indicando cuántos vigilantes
    están disponibles vs. ausentes cada día y quiénes están de permiso/vacaciones/licencia.
    """
    total_emp = len(empleados_df_in)
    ids_activos = set(empleados_df_in["id"].astype(int).tolist()) if not empleados_df_in.empty else set()
    nom_por_id = (
        dict(zip(empleados_df_in["id"].astype(int), empleados_df_in["nombre"]))
        if not empleados_df_in.empty
        else {}
    )

    aprobados = pd.DataFrame()
    if not permisos_df_in.empty:
        aprobados = permisos_df_in[
            (permisos_df_in["estado"] == "APROBADO")
            & (permisos_df_in["empleado_id"].isin(ids_activos))
        ].copy()
        if not aprobados.empty:
            aprobados["_fi"] = pd.to_datetime(aprobados["fecha_inicio"]).dt.date
            aprobados["_ff"] = pd.to_datetime(aprobados["fecha_fin"]).dt.date

    filas = []
    n_dias = max(1, (fecha_hasta - fecha_desde).days + 1)
    for offset in range(n_dias):
        dia = fecha_desde + timedelta(days=offset)
        if aprobados.empty:
            aus_ids = set()
            detalle = "Plantilla completa disponible"
        else:
            dia_ap = aprobados[(aprobados["_fi"] <= dia) & (aprobados["_ff"] >= dia)]
            aus_ids = set(dia_ap["empleado_id"].astype(int).tolist())
            if aus_ids:
                partes = []
                for eid in sorted(aus_ids):
                    tipos_e = ", ".join(pd.unique(dia_ap[dia_ap["empleado_id"] == eid]["tipo_permiso"]))
                    partes.append(f"{nom_por_id.get(eid, f'ID {eid}')} ({tipos_e})")
                detalle = " · ".join(partes)
            else:
                detalle = "Plantilla completa disponible"

        n_aus = len(aus_ids)
        n_disp = max(0, total_emp - n_aus)
        filas.append(
            {
                "fecha": dia,
                "fecha_lbl": dia.strftime("%d/%m"),
                "fecha_completa": dia.strftime("%d/%m/%Y"),
                "disponibles": n_disp,
                "ausentes": n_aus,
                "detalle_ausentes": detalle,
            }
        )
    return pd.DataFrame(filas)



OPCIONES_PERIODO_HIST = [
    "Todo el historial",
    "Hoy",
    "Últimos 7 días",
    "Este mes",
    "Últimos 30 días",
    "Mes anterior",
    "Rango personalizado",
]

OPCIONES_PERIODO_PERMISOS = [
    "Todo el historial",
    "Este mes",
    "Próximos 30 días",
    "Últimos 30 días",
    "Mes anterior",
    "Rango personalizado",
]


def aplicar_filtro_periodo(
    df: pd.DataFrame,
    col_fecha: str,
    periodo: str,
    d_desde=None,
    d_hasta=None,
    col_fecha_fin: str = None,
) -> pd.DataFrame:
    """Filtra un DataFrame por período predefinido o rango personalizado sin modificar el original."""
    if df.empty or periodo == "Todo el historial":
        return df.copy()

    hoy = date.today()
    if periodo == "Hoy":
        ini, fin = hoy, hoy
    elif periodo == "Últimos 7 días":
        ini, fin = hoy - timedelta(days=6), hoy
    elif periodo == "Este mes":
        ini = hoy.replace(day=1)
        sig_mes = (ini.replace(day=28) + timedelta(days=4)).replace(day=1)
        fin = sig_mes - timedelta(days=1)
    elif periodo == "Últimos 30 días":
        ini, fin = hoy - timedelta(days=29), hoy
    elif periodo == "Próximos 30 días":
        ini, fin = hoy, hoy + timedelta(days=30)
    elif periodo == "Mes anterior":
        primero_actual = hoy.replace(day=1)
        fin = primero_actual - timedelta(days=1)
        ini = fin.replace(day=1)
    elif periodo == "Rango personalizado":
        ini = d_desde if d_desde is not None else (hoy - timedelta(days=30))
        fin = d_hasta if d_hasta is not None else hoy
        if fin < ini:
            ini, fin = fin, ini
    else:
        return df.copy()

    s_ini = pd.to_datetime(df[col_fecha], errors="coerce").dt.date
    if col_fecha_fin and col_fecha_fin in df.columns:
        s_fin = pd.to_datetime(df[col_fecha_fin], errors="coerce").dt.date.fillna(s_ini)
        mask = s_ini.notna() & (s_ini <= fin) & (s_fin >= ini)
    else:
        mask = s_ini.notna() & (s_ini >= ini) & (s_ini <= fin)
    return df[mask].copy()


def paginar_df_ui(
    df: pd.DataFrame,
    key_prefix: str,
    opciones=(5, 10, 20, 50),
    default_idx: int = 0,
) -> pd.DataFrame:
    """Renderiza controles compactos de paginación y devuelve la página actual del DataFrame."""
    total = len(df)
    if total == 0:
        return df

    opc_lista = list(opciones) + ["Todos"]
    idx_def = min(default_idx, len(opc_lista) - 1)

    cp1, cp2, cp3 = st.columns([1.8, 0.9, 1.0], vertical_alignment="center")
    tam_sel = cp2.selectbox(
        "Mostrar",
        opc_lista,
        index=idx_def,
        key=f"pag_sz_{key_prefix}",
        label_visibility="collapsed",
        format_func=lambda v: "Mostrar: Todos" if v == "Todos" else f"Mostrar: {v} / pág.",
    )

    if tam_sel == "Todos":
        cp1.caption(f"Mostrando **1–{total}** de **{total}** registro(s)")
        return df

    tam = int(tam_sel)
    total_pags = max(1, (total + tam - 1) // tam)
    if total_pags > 1:
        pag_act = cp3.number_input(
            f"Página (1–{total_pags})",
            min_value=1,
            max_value=total_pags,
            value=1,
            step=1,
            key=f"pag_num_{key_prefix}",
            label_visibility="collapsed",
        )
        pag_act = int(pag_act)
    else:
        pag_act = 1
        cp3.caption("Página 1 / 1")

    inicio = (pag_act - 1) * tam
    fin = min(total, inicio + tam)
    cp1.caption(f"Mostrando **{inicio + 1}–{fin}** de **{total}** registro(s) · Página **{pag_act}/{total_pags}**")
    return df.iloc[inicio:fin]



ESTADOS_LABORALES = ["Activo", "De vacaciones", "Suspendido", "De baja", "Desvinculado"]
TIPOS_CONTRATO = ["Indefinido", "Fijo", "Temporal", "Por servicios"]
TIPOS_DOCUMENTO_RRHH = [
    "Cédula / DNI",
    "Contrato laboral",
    "Certificado",
    "Licencia / Permiso",
    "Hoja de vida / CV",
    "Otro",
]
MOTIVOS_SALIDA_RRHH = [
    "Renuncia voluntaria",
    "Fin de contrato",
    "Despido justificado",
    "Despido sin causa",
    "Abandono de puesto",
    "Mutuo acuerdo",
    "Jubilación / Incapacidad",
    "Otro",
]


def cargar_todos_empleados_rrhh() -> pd.DataFrame:
    """Devuelve TODOS los empleados (activos e históricos/desvinculados) con puesto asignado y cuenta vinculada."""
    conn = get_connection()
    df_all = pd.read_sql_query(
        """
        SELECT e.*,
               p.nombre AS puesto_asignado_nombre,
               p.localidad AS puesto_asignado_localidad,
               (SELECT u.username FROM usuarios u WHERE u.empleado_id = e.id ORDER BY u.id DESC LIMIT 1) AS username_portal,
               (SELECT u.activo FROM usuarios u WHERE u.empleado_id = e.id ORDER BY u.id DESC LIMIT 1) AS usuario_activo
        FROM empleados e
        LEFT JOIN puestos_trabajo p ON e.puesto_asignado_id = p.id
        ORDER BY e.activo DESC, e.codigo ASC
        """,
        conn,
    )
    conn.close()
    if not df_all.empty:
        df_all["estado_laboral"] = df_all.apply(
            lambda r: (
                "Desvinculado"
                if int(r.get("activo") or 0) == 0
                else (str(r.get("estado_laboral") or "Activo").strip() or "Activo")
            ),
            axis=1,
        )
        df_all["tipo_contrato"] = df_all["tipo_contrato"].fillna("Indefinido").replace("", "Indefinido")
        df_all["cargo"] = df_all["cargo"].fillna("Vigilante de Seguridad").replace("", "Vigilante de Seguridad")
    return df_all


def cargar_documentos_empleado(empleado_id=None) -> pd.DataFrame:
    conn = get_connection()
    if empleado_id is not None:
        df_d = pd.read_sql_query(
            """
            SELECT d.*, e.codigo AS codigo_empleado, e.nombre AS nombre_empleado
            FROM documentos_empleado d
            JOIN empleados e ON d.empleado_id = e.id
            WHERE d.empleado_id = ?
            ORDER BY d.id DESC
            """,
            conn,
            params=(int(empleado_id),),
        )
    else:
        df_d = pd.read_sql_query(
            """
            SELECT d.*, e.codigo AS codigo_empleado, e.nombre AS nombre_empleado
            FROM documentos_empleado d
            JOIN empleados e ON d.empleado_id = e.id
            ORDER BY d.id DESC
            """,
            conn,
        )
    conn.close()
    return df_d


def cargar_historial_salarios_puestos(empleado_id=None) -> pd.DataFrame:
    conn = get_connection()
    if empleado_id is not None:
        df_hs = pd.read_sql_query(
            """
            SELECT h.*, e.codigo AS codigo_empleado, e.nombre AS nombre_empleado
            FROM historial_salarios_puestos h
            JOIN empleados e ON h.empleado_id = e.id
            WHERE h.empleado_id = ?
            ORDER BY h.id DESC
            """,
            conn,
            params=(int(empleado_id),),
        )
    else:
        df_hs = pd.read_sql_query(
            """
            SELECT h.*, e.codigo AS codigo_empleado, e.nombre AS nombre_empleado
            FROM historial_salarios_puestos h
            JOIN empleados e ON h.empleado_id = e.id
            ORDER BY h.id DESC
            """,
            conn,
        )
    conn.close()
    return df_hs


def guardar_documento_empleado(
    empleado_id: int,
    tipo_documento: str,
    titulo: str,
    fecha_emision: str,
    fecha_vencimiento: str,
    file_bytes: bytes,
    nombre_archivo: str,
    notas: str,
    subido_por: str,
):
    titulo_c = (titulo or "").strip()
    if len(titulo_c) < 2:
        return False, "Escribe un título descriptivo para el documento."
    if not file_bytes:
        return False, "Adjunta un archivo PDF o imagen (JPG/PNG)."

    carpeta = os.path.join("data", "documentos_empleados")
    os.makedirs(carpeta, exist_ok=True)
    _, ext = os.path.splitext(nombre_archivo or "")
    ext_c = ext.lower() if ext.lower() in (".pdf", ".jpg", ".jpeg", ".png") else ".pdf"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    tipo_slug = "".join(ch if ch.isalnum() else "_" for ch in (tipo_documento or "doc"))[:18]
    ruta = os.path.join(carpeta, f"emp{int(empleado_id)}_{tipo_slug}_{ts}{ext_c}")
    with open(ruta, "wb") as f:
        f.write(file_bytes)

    conn = get_connection()
    conn.execute(
        """
        INSERT INTO documentos_empleado
        (empleado_id, tipo_documento, titulo, fecha_emision, fecha_vencimiento,
         archivo_ruta, archivo_nombre, notas, subido_por, fecha_carga)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            int(empleado_id),
            tipo_documento,
            titulo_c,
            (fecha_emision or "").strip(),
            (fecha_vencimiento or "").strip(),
            ruta,
            nombre_archivo or os.path.basename(ruta),
            (notas or "").strip(),
            subido_por or "admin",
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    conn.commit()
    conn.close()
    return True, f"Documento '{titulo_c}' cargado en el expediente."


def eliminar_documento_empleado(doc_id: int) -> None:
    conn = get_connection()
    row = conn.execute("SELECT archivo_ruta FROM documentos_empleado WHERE id = ?", (int(doc_id),)).fetchone()
    if row and row["archivo_ruta"] and os.path.exists(row["archivo_ruta"]):
        try:
            os.remove(row["archivo_ruta"])
        except OSError:
            pass
    conn.execute("DELETE FROM documentos_empleado WHERE id = ?", (int(doc_id),))
    conn.commit()
    conn.close()


def _nombre_puesto_por_id(conn, puesto_id) -> str:
    if puesto_id is None:
        return "Sin puesto fijo"
    r = conn.execute("SELECT nombre, localidad FROM puestos_trabajo WHERE id = ?", (int(puesto_id),)).fetchone()
    return f"[{r['localidad']}] {r['nombre']}" if r else "Sin puesto fijo"


def crear_empleado_rrhh(
    codigo: str,
    nombre: str,
    cedula: str,
    telefono: str,
    direccion: str,
    contacto_emergencia_nombre: str,
    contacto_emergencia_tel: str,
    banco_nombre: str,
    cuenta_bancaria: str,
    tipo_cuenta_bancaria: str,
    cargo: str,
    puesto_asignado_id,
    tipo_contrato: str,
    fecha_ingreso: date,
    tarifa_hora_base_eur: float,
    uid_rfid: str,
    distancia_domicilio_km: float,
    notas_rrhh: str,
    registrado_por: str,
):
    cod_c = (codigo or "").strip().upper()
    nom_c = (nombre or "").strip()
    if not cod_c or not nom_c:
        return False, "El código y el nombre completo son obligatorios.", None
    uid_c = (uid_rfid or "").strip().upper() or None

    antig_m = max(0.0, round((date.today() - fecha_ingreso).days / 30.4, 1)) if fecha_ingreso else 0.0
    conn = get_connection()
    if conn.execute("SELECT id FROM empleados WHERE upper(codigo) = upper(?)", (cod_c,)).fetchone():
        conn.close()
        return False, f"Ya existe un empleado con el código '{cod_c}'.", None
    if uid_c and conn.execute("SELECT id FROM empleados WHERE upper(uid_rfid) = upper(?)", (uid_c,)).fetchone():
        conn.close()
        return False, f"El token/tarjeta RFID '{uid_c}' ya está asignado a otro empleado.", None

    cur = conn.execute(
        """
        INSERT INTO empleados
        (codigo, nombre, tarifa_hora_base, telefono, telegram_chat_id, uid_rfid,
         antiguedad_meses, distancia_domicilio_km, activo,
         cedula, direccion, contacto_emergencia_nombre, contacto_emergencia_tel,
         banco_nombre, cuenta_bancaria, tipo_cuenta_bancaria, cargo,
         puesto_asignado_id, tipo_contrato, fecha_ingreso, fecha_salida,
         estado_laboral, motivo_salida, notas_rrhh)
        VALUES (?, ?, ?, ?, '', ?, ?, ?, 1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, 'Activo', '', ?)
        """,
        (
            cod_c,
            nom_c,
            float(tarifa_hora_base_eur),
            (telefono or "").strip(),
            uid_c,
            antig_m,
            float(distancia_domicilio_km),
            (cedula or "").strip(),
            (direccion or "").strip(),
            (contacto_emergencia_nombre or "").strip(),
            (contacto_emergencia_tel or "").strip(),
            (banco_nombre or "").strip(),
            (cuenta_bancaria or "").strip(),
            (tipo_cuenta_bancaria or "Corriente").strip(),
            (cargo or "Vigilante de Seguridad").strip(),
            int(puesto_asignado_id) if puesto_asignado_id is not None else None,
            tipo_contrato or "Indefinido",
            fecha_ingreso.isoformat() if fecha_ingreso else date.today().isoformat(),
            (notas_rrhh or "").strip(),
        ),
    )
    nuevo_id = cur.lastrowid
    p_nom = _nombre_puesto_por_id(conn, puesto_asignado_id)
    conn.execute(
        """
        INSERT INTO historial_salarios_puestos
        (empleado_id, fecha_cambio, tipo_evento, tarifa_anterior, tarifa_nueva,
         cargo_anterior, cargo_nuevo, puesto_anterior, puesto_nuevo, tipo_contrato, motivo, registrado_por)
        VALUES (?, ?, 'Contratación', ?, ?, '', ?, '', ?, ?, 'Alta de nuevo empleado', ?)
        """,
        (
            nuevo_id,
            fecha_ingreso.isoformat() if fecha_ingreso else date.today().isoformat(),
            float(tarifa_hora_base_eur),
            float(tarifa_hora_base_eur),
            (cargo or "Vigilante de Seguridad").strip(),
            p_nom,
            tipo_contrato or "Indefinido",
            registrado_por or "admin",
        ),
    )
    conn.commit()
    conn.close()
    return True, f"Empleado '{nom_c}' ({cod_c}) registrado en RRHH.", nuevo_id


def actualizar_expediente_empleado(
    empleado_id: int,
    nombre: str,
    cedula: str,
    telefono: str,
    direccion: str,
    contacto_emergencia_nombre: str,
    contacto_emergencia_tel: str,
    banco_nombre: str,
    cuenta_bancaria: str,
    tipo_cuenta_bancaria: str,
    cargo: str,
    puesto_asignado_id,
    tipo_contrato: str,
    fecha_ingreso_str: str,
    tarifa_hora_base_eur: float,
    uid_rfid: str,
    distancia_domicilio_km: float,
    notas_rrhh: str,
    registrado_por: str,
):
    nom_c = (nombre or "").strip()
    if not nom_c:
        return False, "El nombre completo no puede quedar vacío."
    uid_c = (uid_rfid or "").strip().upper() or None

    conn = get_connection()
    actual = conn.execute("SELECT * FROM empleados WHERE id = ?", (int(empleado_id),)).fetchone()
    if not actual:
        conn.close()
        return False, "El empleado seleccionado no existe."
    if uid_c and conn.execute(
        "SELECT id FROM empleados WHERE upper(uid_rfid) = upper(?) AND id != ?",
        (uid_c, int(empleado_id)),
    ).fetchone():
        conn.close()
        return False, f"El UID RFID '{uid_c}' ya pertenece a otro empleado."

    antig_m = float(actual["antiguedad_meses"] or 0.0)
    if (fecha_ingreso_str or "").strip():
        try:
            fi_dt = date.fromisoformat(fecha_ingreso_str.strip()[:10])
            antig_m = max(0.0, round((date.today() - fi_dt).days / 30.4, 1))
        except ValueError:
            pass

    tar_old = float(actual["tarifa_hora_base"] or 0.0)
    tar_new = float(tarifa_hora_base_eur)
    cargo_old = (actual["cargo"] or "Vigilante de Seguridad").strip()
    cargo_new = (cargo or "Vigilante de Seguridad").strip()
    p_old_id = actual["puesto_asignado_id"]
    p_new_id = int(puesto_asignado_id) if puesto_asignado_id is not None else None
    con_old = (actual["tipo_contrato"] or "Indefinido").strip()
    con_new = (tipo_contrato or "Indefinido").strip()

    conn.execute(
        """
        UPDATE empleados
        SET nombre = ?, cedula = ?, telefono = ?, direccion = ?,
            contacto_emergencia_nombre = ?, contacto_emergencia_tel = ?,
            banco_nombre = ?, cuenta_bancaria = ?, tipo_cuenta_bancaria = ?,
            cargo = ?, puesto_asignado_id = ?, tipo_contrato = ?,
            fecha_ingreso = ?, antiguedad_meses = ?, tarifa_hora_base = ?,
            uid_rfid = ?, distancia_domicilio_km = ?, notas_rrhh = ?
        WHERE id = ?
        """,
        (
            nom_c,
            (cedula or "").strip(),
            (telefono or "").strip(),
            (direccion or "").strip(),
            (contacto_emergencia_nombre or "").strip(),
            (contacto_emergencia_tel or "").strip(),
            (banco_nombre or "").strip(),
            (cuenta_bancaria or "").strip(),
            (tipo_cuenta_bancaria or "Corriente").strip(),
            cargo_new,
            p_new_id,
            con_new,
            (fecha_ingreso_str or "").strip(),
            antig_m,
            tar_new,
            uid_c,
            float(distancia_domicilio_km),
            (notas_rrhh or "").strip(),
            int(empleado_id),
        ),
    )

    if abs(tar_new - tar_old) >= 0.005 or cargo_new != cargo_old or p_new_id != p_old_id or con_new != con_old:
        p_old_nom = _nombre_puesto_por_id(conn, p_old_id)
        p_new_nom = _nombre_puesto_por_id(conn, p_new_id)
        if abs(tar_new - tar_old) >= 0.005 and (cargo_new != cargo_old or p_new_id != p_old_id):
            ev = "Ajuste salarial y cambio de puesto"
        elif abs(tar_new - tar_old) >= 0.005:
            ev = "Aumento / Ajuste salarial"
        elif con_new != con_old:
            ev = "Cambio de contrato"
        else:
            ev = "Cambio de puesto"
        conn.execute(
            """
            INSERT INTO historial_salarios_puestos
            (empleado_id, fecha_cambio, tipo_evento, tarifa_anterior, tarifa_nueva,
             cargo_anterior, cargo_nuevo, puesto_anterior, puesto_nuevo, tipo_contrato, motivo, registrado_por)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Actualización desde Expediente Digital', ?)
            """,
            (
                int(empleado_id),
                date.today().isoformat(),
                ev,
                tar_old,
                tar_new,
                cargo_old,
                cargo_new,
                p_old_nom,
                p_new_nom,
                con_new,
                registrado_por or "admin",
            ),
        )

    conn.commit()
    conn.close()
    return True, "Expediente digital actualizado correctamente."


def registrar_cambio_salario_puesto(
    empleado_id: int,
    fecha_cambio: date,
    tipo_evento: str,
    nueva_tarifa_eur: float,
    nuevo_cargo: str,
    nuevo_puesto_id,
    nuevo_contrato: str,
    motivo: str,
    registrado_por: str,
):
    conn = get_connection()
    actual = conn.execute("SELECT * FROM empleados WHERE id = ?", (int(empleado_id),)).fetchone()
    if not actual:
        conn.close()
        return False, "El empleado no existe."

    tar_old = float(actual["tarifa_hora_base"] or 0.0)
    cargo_old = (actual["cargo"] or "Vigilante de Seguridad").strip()
    p_old_nom = _nombre_puesto_por_id(conn, actual["puesto_asignado_id"])
    p_new_id = int(nuevo_puesto_id) if nuevo_puesto_id is not None else None
    p_new_nom = _nombre_puesto_por_id(conn, p_new_id)
    cargo_new = (nuevo_cargo or cargo_old).strip()
    con_new = (nuevo_contrato or actual["tipo_contrato"] or "Indefinido").strip()

    conn.execute(
        """
        UPDATE empleados
        SET tarifa_hora_base = ?, cargo = ?, puesto_asignado_id = ?, tipo_contrato = ?
        WHERE id = ?
        """,
        (float(nueva_tarifa_eur), cargo_new, p_new_id, con_new, int(empleado_id)),
    )
    conn.execute(
        """
        INSERT INTO historial_salarios_puestos
        (empleado_id, fecha_cambio, tipo_evento, tarifa_anterior, tarifa_nueva,
         cargo_anterior, cargo_nuevo, puesto_anterior, puesto_nuevo, tipo_contrato, motivo, registrado_por)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            int(empleado_id),
            fecha_cambio.isoformat() if fecha_cambio else date.today().isoformat(),
            tipo_evento or "Ajuste salarial / Puesto",
            tar_old,
            float(nueva_tarifa_eur),
            cargo_old,
            cargo_new,
            p_old_nom,
            p_new_nom,
            con_new,
            (motivo or "").strip() or "Actualización de condiciones laborales.",
            registrado_por or "admin",
        ),
    )
    conn.commit()
    conn.close()
    return True, "Cambio salarial / de puesto registrado en el historial."


def cambiar_estado_empleado_rrhh(
    empleado_id: int,
    nuevo_estado: str,
    fecha_evento: date,
    motivo: str,
    registrado_por: str,
    desactivar_usuario: bool = True,
    reactivar_usuario: bool = True,
    nuevo_contrato_reingreso: str = None,
    nueva_tarifa_reingreso_eur: float = None,
):
    if nuevo_estado not in ESTADOS_LABORALES:
        return False, "Estado laboral no válido."
    conn = get_connection()
    actual = conn.execute("SELECT * FROM empleados WHERE id = ?", (int(empleado_id),)).fetchone()
    if not actual:
        conn.close()
        return False, "El empleado no existe."

    est_anterior = "Desvinculado" if int(actual["activo"] or 0) == 0 else (actual["estado_laboral"] or "Activo")
    f_ev_str = fecha_evento.isoformat() if fecha_evento else date.today().isoformat()
    motivo_c = (motivo or "").strip()
    p_nom_act = _nombre_puesto_por_id(conn, actual["puesto_asignado_id"])
    tar_act = float(actual["tarifa_hora_base"] or 0.0)
    cargo_act = (actual["cargo"] or "Vigilante de Seguridad").strip()
    con_act = (actual["tipo_contrato"] or "Indefinido").strip()

    if nuevo_estado == "Desvinculado":
        conn.execute(
            """
            UPDATE empleados
            SET activo = 0,
                estado_laboral = 'Desvinculado',
                fecha_salida = ?,
                motivo_salida = ?
            WHERE id = ?
            """,
            (f_ev_str, motivo_c or "Desvinculación registrada", int(empleado_id)),
        )
        if desactivar_usuario:
            conn.execute("UPDATE usuarios SET activo = 0 WHERE empleado_id = ?", (int(empleado_id),))
        conn.execute(
            """
            INSERT INTO historial_salarios_puestos
            (empleado_id, fecha_cambio, tipo_evento, tarifa_anterior, tarifa_nueva,
             cargo_anterior, cargo_nuevo, puesto_anterior, puesto_nuevo, tipo_contrato, motivo, registrado_por)
            VALUES (?, ?, 'Desvinculación', ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(empleado_id),
                f_ev_str,
                tar_act,
                tar_act,
                cargo_act,
                cargo_act,
                p_nom_act,
                p_nom_act,
                con_act,
                motivo_c or "Salida de la empresa (historial conservado)",
                registrado_por or "admin",
            ),
        )
        msg = (
            f"Empleado '{actual['nombre']}' desactivado (Desvinculado) el {f_ev_str}. "
            "Se conserva todo su historial de asistencias, pagos, faltas, documentos e incidencias."
        )
    elif est_anterior == "Desvinculado" and nuevo_estado == "Activo":
        tar_new = float(nueva_tarifa_reingreso_eur) if nueva_tarifa_reingreso_eur is not None else tar_act
        con_new = nuevo_contrato_reingreso or con_act
        conn.execute(
            """
            UPDATE empleados
            SET activo = 1,
                estado_laboral = 'Activo',
                fecha_salida = NULL,
                motivo_salida = '',
                tipo_contrato = ?,
                tarifa_hora_base = ?
            WHERE id = ?
            """,
            (con_new, tar_new, int(empleado_id)),
        )
        if reactivar_usuario:
            conn.execute("UPDATE usuarios SET activo = 1 WHERE empleado_id = ?", (int(empleado_id),))
        conn.execute(
            """
            INSERT INTO historial_salarios_puestos
            (empleado_id, fecha_cambio, tipo_evento, tarifa_anterior, tarifa_nueva,
             cargo_anterior, cargo_nuevo, puesto_anterior, puesto_nuevo, tipo_contrato, motivo, registrado_por)
            VALUES (?, ?, 'Reingreso', ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(empleado_id),
                f_ev_str,
                tar_act,
                tar_new,
                cargo_act,
                cargo_act,
                p_nom_act,
                p_nom_act,
                con_new,
                motivo_c or "Reingreso a plantilla activa",
                registrado_por or "admin",
            ),
        )
        msg = f"Empleado '{actual['nombre']}' reactivado correctamente (Reingreso registrado)."
    else:
        conn.execute(
            "UPDATE empleados SET activo = 1, estado_laboral = ? WHERE id = ?",
            (nuevo_estado, int(empleado_id)),
        )
        conn.execute(
            """
            INSERT INTO historial_salarios_puestos
            (empleado_id, fecha_cambio, tipo_evento, tarifa_anterior, tarifa_nueva,
             cargo_anterior, cargo_nuevo, puesto_anterior, puesto_nuevo, tipo_contrato, motivo, registrado_por)
            VALUES (?, ?, 'Cambio de estado', ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(empleado_id),
                f_ev_str,
                tar_act,
                tar_act,
                cargo_act,
                cargo_act,
                p_nom_act,
                p_nom_act,
                con_act,
                f"Estado: {est_anterior} -> {nuevo_estado}" + (f" · {motivo_c}" if motivo_c else ""),
                registrado_por or "admin",
            ),
        )
        msg = f"Estado de '{actual['nombre']}' actualizado a '{nuevo_estado}'."

    conn.commit()
    conn.close()
    return True, msg


def _iniciales_nombre(nombre: str) -> str:
    partes = [p for p in str(nombre or "").strip().split() if p]
    if not partes:
        return "EM"
    if len(partes) == 1:
        return partes[0][:2].upper()
    return (partes[0][0] + partes[1][0]).upper()


def _nombre_corto_avatar(nombre: str) -> str:
    partes = [p for p in str(nombre or "").strip().split() if p]
    if not partes:
        return "Empleado"
    if len(partes) == 1:
        return partes[0]
    return f"{partes[0]} {partes[1][0]}."




DIAS_SEMANA_ES = [
    (0, "Lun"), (1, "Mar"), (2, "Mié"), (3, "Jue"), (4, "Vie"), (5, "Sáb"), (6, "Dom")
]
DIAS_LARGO_ES = {
    0: "Lunes", 1: "Martes", 2: "Miércoles", 3: "Jueves", 4: "Viernes", 5: "Sábado", 6: "Domingo"
}
MESES_LARGO_ES = {
    1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril", 5: "Mayo", 6: "Junio",
    7: "Julio", 8: "Agosto", 9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre",
}


def formatear_hm(minutos: int) -> str:
    m = max(0, int(round(minutos or 0)))
    return f"{m // 60:02d}:{m % 60:02d}"


def formatear_hm_texto(minutos: int) -> str:
    m = max(0, int(round(minutos or 0)))
    return f"{m // 60}h {m % 60:02d} min"


def formatear_balance_min(diff_min: int) -> str:
    val = int(round(diff_min or 0))
    signo = "+" if val >= 0 else "-"
    a = abs(val)
    return f"{signo}{a // 60}:{a % 60:02d}"


def formatear_dias_semana_cod(dias_str: str) -> str:
    mapa = dict(DIAS_SEMANA_ES)
    partes = [int(x.strip()) for x in str(dias_str or "").split(",") if x.strip().isdigit()]
    if not partes:
        return "—"
    if sorted(set(partes)) == [0, 1, 2, 3, 4, 5, 6]:
        return "Todos los días"
    if sorted(set(partes)) == [0, 1, 2, 3, 4]:
        return "Lun–Vie"
    if sorted(set(partes)) == [0, 1, 2, 3, 4, 5]:
        return "Lun–Sáb"
    return ", ".join(mapa[d] for d in sorted(set(partes)) if d in mapa)


def cargar_turnos_programados(solo_activos: bool = True) -> pd.DataFrame:
    conn = get_connection()
    where_sql = "WHERE tp.activo = 1" if solo_activos else ""
    df_tp = pd.read_sql_query(
        f"""
        SELECT tp.*,
               COALESCE(e.codigo, 'VACANTE') AS codigo_empleado,
               COALESCE(e.nombre, 'Sin asignar') AS nombre_empleado,
               COALESCE(e.telefono, '') AS telefono_empleado,
               COALESCE(e.estado_laboral, 'Activo') AS estado_laboral_empleado,
               COALESCE(e.activo, 1) AS empleado_activo,
               p.nombre AS puesto_nombre, p.localidad,
               es.nombre AS sustituye_nombre
        FROM turnos_programados tp
        LEFT JOIN empleados e ON tp.empleado_id = e.id
        LEFT JOIN empleados es ON tp.sustituye_a_empleado_id = es.id
        JOIN puestos_trabajo p ON tp.puesto_id = p.id
        {where_sql}
        ORDER BY tp.activo DESC, tp.hora_inicio ASC, COALESCE(e.nombre, 'ZZZ') ASC
        """,
        conn,
    )
    conn.close()
    return df_tp


def guardar_turno_programado(
    empleado_id,
    puesto_id: int,
    fecha_especifica: str,
    dias_semana: list,
    hora_inicio: str,
    hora_fin: str,
    tolerancia_min: int,
    requiere_gps: bool,
    notas: str,
    creado_por: str,
    tipo_turno: str = "AUTO",
    estado_asignacion: str = None,
    sustituye_a_empleado_id=None,
    plaza_num: int = 1,
) -> tuple:
    f_esp = (fecha_especifica or "").strip()
    d_str = ",".join(str(int(d)) for d in sorted(set(dias_semana))) if dias_semana else ""
    if not f_esp and not d_str:
        return False, "Selecciona al menos un día de la semana o una fecha específica."
    tol_c = max(0, min(180, int(tolerancia_min or 15)))
    h_ini_c = hora_inicio.strip()[:5]
    h_fin_c = hora_fin.strip()[:5]
    tt_up = (tipo_turno or "AUTO").strip().upper()
    if tt_up not in ("DIURNO", "NOCTURNO"):
        tt_up = clasificar_tipo_turno(h_ini_c, h_fin_c)
    emp_v = int(empleado_id) if (empleado_id is not None and str(empleado_id).strip() != "") else None
    est_asig = estado_asignacion or ("SIN_CUBRIR" if emp_v is None else "ASIGNADO")
    sust_v = int(sustituye_a_empleado_id) if (sustituye_a_empleado_id is not None and str(sustituye_a_empleado_id).strip() != "") else None
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO turnos_programados
        (empleado_id, puesto_id, fecha, dias_semana, hora_inicio, hora_fin,
         tipo_turno, tolerancia_min, requiere_gps, notas, activo, creado_por,
         estado_asignacion, sustituye_a_empleado_id, plaza_num)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?)
        """,
        (
            emp_v,
            int(puesto_id),
            f_esp,
            "" if f_esp else d_str,
            h_ini_c,
            h_fin_c,
            tt_up,
            tol_c,
            1 if requiere_gps else 0,
            (notas or "").strip(),
            creado_por or "admin",
            est_asig,
            sust_v,
            max(1, int(plaza_num or 1)),
        ),
    )
    conn.commit()
    conn.close()
    etq_tt = "Normal Nocturno" if tt_up == "NOCTURNO" else "Normal Diurno"
    return True, f"Turno ({etq_tt}) guardado correctamente."


def eliminar_turno_programado(turno_id: int) -> None:
    conn = get_connection()
    conn.execute("UPDATE turnos_programados SET activo = 0 WHERE id = ?", (int(turno_id),))
    conn.commit()
    conn.close()


def obtener_turno_programado_empleado_fecha(empleado_id: int, fecha_obj: date):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT tp.*, p.nombre AS puesto_nombre, p.localidad
        FROM turnos_programados tp
        JOIN puestos_trabajo p ON tp.puesto_id = p.id
        WHERE tp.activo = 1 AND tp.empleado_id = ?
        ORDER BY CASE WHEN TRIM(COALESCE(tp.fecha, '')) != '' THEN 0 ELSE 1 END, tp.id DESC
        """,
        (int(empleado_id),),
    ).fetchall()
    conn.close()
    for r in rows:
        d = dict(r)
        if turno_aplica_en_fecha(d, fecha_obj):
            return d
    return None


def cargar_descansos_fichajes(fichaje_ids: list = None) -> pd.DataFrame:
    conn = get_connection()
    if fichaje_ids:
        ph = ",".join("?" for _ in fichaje_ids)
        df_d = pd.read_sql_query(
            f"SELECT * FROM fichajes_descansos WHERE fichaje_id IN ({ph}) ORDER BY id ASC",
            conn,
            params=[int(x) for x in fichaje_ids],
        )
    else:
        df_d = pd.read_sql_query("SELECT * FROM fichajes_descansos ORDER BY id DESC LIMIT 400", conn)
    conn.close()
    return df_d


def iniciar_descanso_fichaje(fichaje_id: int, tipo: str = "Descanso") -> tuple:
    conn = get_connection()
    ab = conn.execute(
        "SELECT id FROM fichajes_descansos WHERE fichaje_id = ? AND fin IS NULL",
        (int(fichaje_id),),
    ).fetchone()
    if ab:
        conn.close()
        return False, "Ya hay un descanso en curso para este turno."
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    conn.execute(
        "INSERT INTO fichajes_descansos (fichaje_id, inicio, fin, duracion_min, tipo) VALUES (?, ?, NULL, 0, ?)",
        (int(fichaje_id), ahora_iso, (tipo or "Descanso").strip()),
    )
    conn.commit()
    conn.close()
    return True, f"Pausa ({tipo}) iniciada a las {ahora_iso[11:16]}."


def finalizar_descanso_fichaje(fichaje_id: int) -> tuple:
    conn = get_connection()
    ab = conn.execute(
        "SELECT id, inicio, tipo FROM fichajes_descansos WHERE fichaje_id = ? AND fin IS NULL ORDER BY id DESC LIMIT 1",
        (int(fichaje_id),),
    ).fetchone()
    if not ab:
        conn.close()
        return False, "No hay ninguna pausa activa en este turno."
    ahora_dt = datetime.now()
    ini_dt = datetime.fromisoformat(ab["inicio"])
    dur_min = max(1, int(round((ahora_dt - ini_dt).total_seconds() / 60.0)))
    conn.execute(
        "UPDATE fichajes_descansos SET fin = ?, duracion_min = ? WHERE id = ?",
        (ahora_dt.isoformat(timespec="seconds"), dur_min, ab["id"]),
    )
    tot_desc = int(
        conn.execute(
            "SELECT COALESCE(SUM(duracion_min), 0) FROM fichajes_descansos WHERE fichaje_id = ?",
            (int(fichaje_id),),
        ).fetchone()[0]
        or 0
    )
    conn.execute("UPDATE fichajes SET minutos_descanso = ? WHERE id = ?", (tot_desc, int(fichaje_id)))
    conn.commit()
    conn.close()
    return True, f"Pausa finalizada ({dur_min} min). Total descansos del turno: {tot_desc} min."


def cerrar_ponche_salida_completo(
    fichaje_id: int,
    salida_dt: datetime,
    jornada_estandar_h: float,
    factor_hora_extra: float,
    plus_nocturnidad: float,
    foto_salida_bytes=None,
) -> tuple:
    conn = get_connection()
    row = conn.execute(
        """
        SELECT f.*, e.tarifa_hora_base, COALESCE(NULLIF(p.tarifa_cliente_hora, 0), c.tarifa_hora_facturada) AS tarifa_hora_facturada
        FROM fichajes f
        JOIN empleados e ON f.empleado_id = e.id
        JOIN puestos_trabajo p ON f.puesto_id = p.id
        JOIN empresas_cliente c ON p.empresa_id = c.id
        WHERE f.id = ?
        """,
        (int(fichaje_id),),
    ).fetchone()
    if not row:
        conn.close()
        return False, "El turno seleccionado no existe."
    entrada_dt = datetime.fromisoformat(row["entrada"])
    if salida_dt <= entrada_dt:
        conn.close()
        return False, "La hora de salida debe ser posterior a la hora de entrada."

    # Cerrar automáticamente cualquier descanso que haya quedado abierto
    ab_desc = conn.execute(
        "SELECT id, inicio FROM fichajes_descansos WHERE fichaje_id = ? AND fin IS NULL",
        (int(fichaje_id),),
    ).fetchall()
    for d_r in ab_desc:
        d_ini = datetime.fromisoformat(d_r["inicio"])
        d_fin = salida_dt if salida_dt > d_ini else (d_ini + timedelta(minutes=1))
        d_min = max(1, int(round((d_fin - d_ini).total_seconds() / 60.0)))
        conn.execute(
            "UPDATE fichajes_descansos SET fin = ?, duracion_min = ? WHERE id = ?",
            (d_fin.isoformat(timespec="seconds"), d_min, d_r["id"]),
        )

    tot_desc_db = int(
        conn.execute(
            "SELECT COALESCE(SUM(duracion_min), 0) FROM fichajes_descansos WHERE fichaje_id = ?",
            (int(fichaje_id),),
        ).fetchone()[0]
        or 0
    )
    min_desc = max(int(row["minutos_descanso"] or 0), tot_desc_db)

    calc = calcular_horas_y_costes(
        entrada=entrada_dt,
        salida=salida_dt,
        tarifa_hora_base=float(row["tarifa_hora_base"]),
        tarifa_hora_facturada=float(row["tarifa_hora_facturada"]),
        jornada_estandar_h=jornada_estandar_h,
        factor_hora_extra=factor_hora_extra,
        plus_nocturnidad=plus_nocturnidad,
        minutos_descanso=min_desc,
    )
    ruta_sal = guardar_selfie(foto_salida_bytes, "salida", int(row["empleado_id"])) if foto_salida_bytes else row["foto_salida"]
    conn.execute(
        """
        UPDATE fichajes
        SET salida = ?, foto_salida = ?, minutos_descanso = ?,
            horas_ordinarias = ?, horas_extra = ?, horas_nocturnas = ?,
            pago_ordinario = ?, pago_extra = ?, pago_nocturno = ?,
            coste_laboral = ?, ingreso_facturado = ?, margen_neto = ?, estado = 'CERRADO'
        WHERE id = ?
        """,
        (
            salida_dt.isoformat(timespec="seconds"),
            ruta_sal,
            int(calc["minutos_descanso"]),
            calc["horas_ordinarias"],
            calc["horas_extra"],
            calc["horas_nocturnas"],
            calc["pago_ordinario"],
            calc["pago_extra"],
            calc["pago_nocturno"],
            calc["coste_laboral"],
            calc["ingreso_facturado"],
            calc["margen_neto"],
            int(fichaje_id),
        ),
    )
    conn.commit()
    conn.close()
    return True, calc


def cargar_solicitudes_correccion_ponche() -> pd.DataFrame:
    conn = get_connection()
    df_sc = pd.read_sql_query(
        """
        SELECT s.*, e.codigo AS codigo_empleado, e.nombre AS nombre_empleado,
               p.nombre AS puesto_nombre, p.localidad,
               f.entrada AS entrada_original, f.salida AS salida_original,
               COALESCE(f.minutos_descanso, 0) AS descanso_original
        FROM solicitudes_correccion_ponche s
        JOIN empleados e ON s.empleado_id = e.id
        JOIN puestos_trabajo p ON s.puesto_id = p.id
        LEFT JOIN fichajes f ON s.fichaje_id = f.id
        ORDER BY CASE WHEN s.estado = 'PENDIENTE' THEN 0 ELSE 1 END, s.id DESC
        """,
        conn,
    )
    conn.close()
    return df_sc


def crear_solicitud_correccion_ponche(
    fichaje_id,
    empleado_id: int,
    puesto_id: int,
    tipo_solicitud: str,
    entrada_propuesta_dt: datetime,
    salida_propuesta_dt,
    descanso_min_propuesto: int,
    motivo: str,
    usuario_actor: dict,
) -> tuple:
    mot_c = (motivo or "").strip()
    if len(mot_c) < 5:
        return False, "Describe el motivo de la corrección (mínimo 5 caracteres)."
    if salida_propuesta_dt is not None and salida_propuesta_dt <= entrada_propuesta_dt:
        return False, "La hora de salida propuesta debe ser posterior a la entrada."

    conn = get_connection()
    conn.execute(
        """
        INSERT INTO solicitudes_correccion_ponche
        (fichaje_id, empleado_id, puesto_id, tipo_solicitud, entrada_propuesta, salida_propuesta,
         descanso_min_propuesto, motivo, estado, solicitado_por_usuario_id, solicitado_por_nombre, fecha_solicitud)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'PENDIENTE', ?, ?, ?)
        """,
        (
            int(fichaje_id) if fichaje_id is not None else None,
            int(empleado_id),
            int(puesto_id),
            tipo_solicitud,
            entrada_propuesta_dt.isoformat(timespec="seconds"),
            salida_propuesta_dt.isoformat(timespec="seconds") if salida_propuesta_dt is not None else None,
            max(0, int(descanso_min_propuesto or 0)),
            mot_c,
            int(usuario_actor["id"]) if usuario_actor.get("id") is not None else None,
            usuario_actor.get("nombre_completo") or usuario_actor.get("username") or "Usuario",
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    conn.commit()
    conn.close()
    return True, "Solicitud de corrección enviada. Queda pendiente de autorización del administrador."


def resolver_solicitud_correccion_ponche(
    solicitud_id: int,
    aprobar: bool,
    nota_revision: str,
    usuario_admin: dict,
    jornada_estandar_h: float,
    factor_hora_extra: float,
    plus_nocturnidad: float,
) -> tuple:
    if usuario_admin.get("rol") not in ("ADMIN", "ADMIN_INTERNO"):
        return False, "Solo un Administrador puede autorizar o rechazar correcciones de ponche."

    conn = get_connection()
    sol = conn.execute("SELECT * FROM solicitudes_correccion_ponche WHERE id = ?", (int(solicitud_id),)).fetchone()
    if not sol:
        conn.close()
        return False, "La solicitud no existe."
    if sol["estado"] != "PENDIENTE":
        conn.close()
        return False, "Esta solicitud ya fue procesada anteriormente."

    ahora_iso = datetime.now().isoformat(timespec="seconds")
    rev_nom = usuario_admin.get("nombre_completo") or usuario_admin.get("username") or "Admin"
    rev_uid = int(usuario_admin["id"]) if usuario_admin.get("id") is not None else None

    if not aprobar:
        conn.execute(
            """
            UPDATE solicitudes_correccion_ponche
            SET estado = 'RECHAZADA', revisado_por_usuario_id = ?, revisado_por_nombre = ?,
                fecha_revision = ?, nota_revision = ?
            WHERE id = ?
            """,
            (rev_uid, rev_nom, ahora_iso, (nota_revision or "").strip(), int(solicitud_id)),
        )
        conn.commit()
        conn.close()
        return True, "Solicitud de corrección rechazada."

    # Aprobar: actualizar fichaje existente o insertar ponche omitido y recalcular horas y costes
    emp_r = conn.execute("SELECT tarifa_hora_base FROM empleados WHERE id = ?", (sol["empleado_id"],)).fetchone()
    pue_r = conn.execute(
        """
        SELECT p.latitud, p.longitud, COALESCE(NULLIF(p.tarifa_cliente_hora, 0), c.tarifa_hora_facturada) AS tarifa_hora_facturada
        FROM puestos_trabajo p
        JOIN empresas_cliente c ON p.empresa_id = c.id
        WHERE p.id = ?
        """,
        (sol["puesto_id"],),
    ).fetchone()
    if not emp_r or not pue_r:
        conn.close()
        return False, "No se encontraron los datos del empleado o del puesto."

    ent_dt = datetime.fromisoformat(sol["entrada_propuesta"])
    sal_dt = datetime.fromisoformat(sol["salida_propuesta"]) if sol["salida_propuesta"] else None
    desc_m = max(0, int(sol["descanso_min_propuesto"] or 0))

    # Calcular tardanza si había turno programado ese día
    min_tard = 0
    tp_id = None
    tp_match = None
    for tr in conn.execute(
        "SELECT * FROM turnos_programados WHERE activo = 1 AND empleado_id = ?",
        (sol["empleado_id"],),
    ).fetchall():
        td = dict(tr)
        if turno_aplica_en_fecha(td, ent_dt.date()):
            tp_match = td
            break
    if tp_match:
        tp_id = int(tp_match["id"])
        min_tard, _ = calcular_tardanza_entrada(ent_dt, tp_match["hora_inicio"], int(tp_match["tolerancia_min"] or 15))

    if sal_dt is not None:
        calc = calcular_horas_y_costes(
            entrada=ent_dt,
            salida=sal_dt,
            tarifa_hora_base=float(emp_r["tarifa_hora_base"]),
            tarifa_hora_facturada=float(pue_r["tarifa_hora_facturada"]),
            jornada_estandar_h=jornada_estandar_h,
            factor_hora_extra=factor_hora_extra,
            plus_nocturnidad=plus_nocturnidad,
            minutos_descanso=desc_m,
        )
        est_f = "CERRADO"
    else:
        calc = {
            "horas_ordinarias": 0.0, "horas_extra": 0.0, "horas_nocturnas": 0.0,
            "minutos_descanso": desc_m, "pago_ordinario": 0.0, "pago_extra": 0.0,
            "pago_nocturno": 0.0, "coste_laboral": 0.0, "ingreso_facturado": 0.0, "margen_neto": 0.0,
        }
        est_f = "ABIERTO"

    if sol["fichaje_id"] is not None:
        conn.execute(
            """
            UPDATE fichajes
            SET puesto_id = ?, entrada = ?, salida = ?, minutos_descanso = ?, minutos_tardanza = ?,
                turno_programado_id = COALESCE(turno_programado_id, ?),
                horas_ordinarias = ?, horas_extra = ?, horas_nocturnas = ?,
                pago_ordinario = ?, pago_extra = ?, pago_nocturno = ?,
                coste_laboral = ?, ingreso_facturado = ?, margen_neto = ?, estado = ?,
                corregido_por = ?, motivo_correccion = ?
            WHERE id = ?
            """,
            (
                int(sol["puesto_id"]),
                ent_dt.isoformat(timespec="seconds"),
                sal_dt.isoformat(timespec="seconds") if sal_dt else None,
                int(calc["minutos_descanso"]),
                int(min_tard),
                tp_id,
                calc["horas_ordinarias"], calc["horas_extra"], calc["horas_nocturnas"],
                calc["pago_ordinario"], calc["pago_extra"], calc["pago_nocturno"],
                calc["coste_laboral"], calc["ingreso_facturado"], calc["margen_neto"],
                est_f,
                rev_nom,
                sol["motivo"],
                int(sol["fichaje_id"]),
            ),
        )
    else:
        conn.execute(
            """
            INSERT INTO fichajes
            (empleado_id, puesto_id, entrada, salida, lat_entrada, lon_entrada, distancia_m,
             en_geocerca, origen_marcaje, modo_red, minutos_descanso, minutos_tardanza,
             turno_programado_id, horas_ordinarias, horas_extra, horas_nocturnas,
             pago_ordinario, pago_extra, pago_nocturno, coste_laboral, ingreso_facturado,
             margen_neto, estado, corregido_por, motivo_correccion)
            VALUES (?, ?, ?, ?, ?, ?, 0.0, 1, 'CORRECCION_ADMIN', 'PORTAL_WEB', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(sol["empleado_id"]),
                int(sol["puesto_id"]),
                ent_dt.isoformat(timespec="seconds"),
                sal_dt.isoformat(timespec="seconds") if sal_dt else None,
                float(pue_r["latitud"]),
                float(pue_r["longitud"]),
                int(calc["minutos_descanso"]),
                int(min_tard),
                tp_id,
                calc["horas_ordinarias"], calc["horas_extra"], calc["horas_nocturnas"],
                calc["pago_ordinario"], calc["pago_extra"], calc["pago_nocturno"],
                calc["coste_laboral"], calc["ingreso_facturado"], calc["margen_neto"],
                est_f,
                rev_nom,
                sol["motivo"],
            ),
        )

    conn.execute(
        """
        UPDATE solicitudes_correccion_ponche
        SET estado = 'APROBADA', revisado_por_usuario_id = ?, revisado_por_nombre = ?,
            fecha_revision = ?, nota_revision = ?
        WHERE id = ?
        """,
        (rev_uid, rev_nom, ahora_iso, (nota_revision or "").strip(), int(solicitud_id)),
    )
    conn.commit()
    conn.close()
    return True, "Corrección autorizada y aplicada al registro de asistencia (horas y pagos recalculados)."


def cargar_alertas_ausencia(solo_hoy: bool = False) -> pd.DataFrame:
    conn = get_connection()
    where_s = "WHERE a.fecha = ?" if solo_hoy else ""
    params = (date.today().isoformat(),) if solo_hoy else ()
    df_a = pd.read_sql_query(
        f"""
        SELECT a.*, e.codigo AS codigo_empleado, e.nombre AS nombre_empleado,
               e.telefono AS telefono_empleado, p.nombre AS puesto_nombre, p.localidad
        FROM alertas_ausencia_log a
        JOIN empleados e ON a.empleado_id = e.id
        JOIN puestos_trabajo p ON a.puesto_id = p.id
        {where_s}
        ORDER BY CASE WHEN a.estado = 'ACTIVA' THEN 0 ELSE 1 END, a.fecha DESC, a.hora_esperada ASC
        """,
        conn,
        params=params,
    )
    conn.close()
    return df_a


def actualizar_estado_alerta_ausencia(alerta_id: int, nuevo_estado: str, actor_nombre: str, nota: str = "") -> None:
    if nuevo_estado not in ("ACTIVA", "ATENDIDA", "JUSTIFICADA", "NO_PRESENTADO"):
        return
    conn = get_connection()
    conn.execute(
        """
        UPDATE alertas_ausencia_log
        SET estado = ?, atendida_por = ?, fecha_atencion = ?, nota = ?
        WHERE id = ?
        """,
        (nuevo_estado, actor_nombre, datetime.now().isoformat(timespec="seconds"), (nota or "").strip(), int(alerta_id)),
    )
    conn.commit()
    conn.close()


def construir_reporte_ausencias_y_tardanzas(
    turnos_df: pd.DataFrame,
    fichajes_df_in: pd.DataFrame,
    permisos_df_in: pd.DataFrame,
    fecha_desde: date,
    fecha_hasta: date,
    ahora_dt: datetime = None,
) -> tuple:
    """
    Evalúa cada día en [fecha_desde .. fecha_hasta] contra los turnos programados activos.
    Devuelve `(ausencias_df, tardanzas_df)`:
    - `ausencias_df` clasifica cada falta de ponche en 'Ausencia Justificada' (si hay permiso APROBADO)
      o 'Ausencia No Justificada' (si no se presentó sin permiso).
    - `tardanzas_df` lista los ponches cuya entrada superó la hora programada + tolerancia.
    """
    ref_now = ahora_dt or datetime.now()
    hoy_d = ref_now.date()
    if turnos_df.empty:
        return pd.DataFrame(), pd.DataFrame()

    # Indexar fichajes por (empleado_id, fecha_iso)
    fic_map = {}
    if not fichajes_df_in.empty:
        for _, fr in fichajes_df_in.iterrows():
            f_iso = str(fr.get("entrada") or "")[:10]
            if f_iso:
                fic_map.setdefault((int(fr["empleado_id"]), f_iso), []).append(fr)

    # Permisos aprobados
    perm_ap = pd.DataFrame()
    if not permisos_df_in.empty:
        perm_ap = permisos_df_in[permisos_df_in["estado"] == "APROBADO"].copy()
        if not perm_ap.empty:
            perm_ap["_fi"] = pd.to_datetime(perm_ap["fecha_inicio"], errors="coerce").dt.date
            perm_ap["_ff"] = pd.to_datetime(perm_ap["fecha_fin"], errors="coerce").dt.date

    aus_rows = []
    tard_rows = []
    n_dias = max(1, (fecha_hasta - fecha_desde).days + 1)

    for offset in range(n_dias):
        dia = fecha_desde + timedelta(days=offset)
        if dia > hoy_d:
            continue
        dia_iso = dia.isoformat()
        for _, tr in turnos_df.iterrows():
            td = tr.to_dict()
            if not turno_aplica_en_fecha(td, dia):
                continue

            if td.get('empleado_id') is None or pd.isna(td.get('empleado_id')):
                continue
            emp_id = int(td['empleado_id'])
            tol = int(td.get("tolerancia_min") if pd.notna(td.get("tolerancia_min")) else 15)
            h_ini_s = str(td["hora_inicio"])
            fics_dia = fic_map.get((emp_id, dia_iso), [])

            if fics_dia:
                # Evaluar tardanza con la primera entrada del día
                fics_ord = sorted(fics_dia, key=lambda r: str(r["entrada"]))
                prim_f = fics_ord[0]
                ent_dt = datetime.fromisoformat(str(prim_f["entrada"]))
                min_ret, es_tard = calcular_tardanza_entrada(ent_dt, h_ini_s, tol)
                min_guard = int(prim_f.get("minutos_tardanza") or 0) if pd.notna(prim_f.get("minutos_tardanza")) else 0
                min_final = max(min_ret, min_guard)
                if es_tard or min_final > tol:
                    tard_rows.append(
                        {
                            "Fecha": dia.strftime("%d/%m/%Y"),
                            "fecha_iso": dia_iso,
                            "Código": td["codigo_empleado"],
                            "Vigilante": td["nombre_empleado"],
                            "Localidad": td["localidad"],
                            "Puesto": td["puesto_nombre"],
                            "Hora Programada": h_ini_s,
                            "Hora Ponche": ent_dt.strftime("%H:%M"),
                            "Retraso (min)": min_final,
                            "Tolerancia (min)": tol,
                            "Método": prim_f.get("origen_marcaje") or "APP_MOVIL",
                        }
                    )
            else:
                # Si es hoy, solo contar ausencia si ya pasó hora_inicio + tolerancia
                if dia == hoy_d:
                    try:
                        hh, mm = [int(x) for x in h_ini_s.split(":")[:2]]
                        lim_dt = ref_now.replace(hour=hh, minute=mm, second=0, microsecond=0) + timedelta(minutes=tol)
                        if ref_now < lim_dt:
                            continue
                    except ValueError:
                        pass

                justif_txt = ""
                if not perm_ap.empty:
                    m_p = perm_ap[(perm_ap["empleado_id"] == emp_id) & (perm_ap["_fi"] <= dia) & (perm_ap["_ff"] >= dia)]
                    if not m_p.empty:
                        justif_txt = str(m_p.iloc[0]["tipo_permiso"])

                aus_rows.append(
                    {
                        "Fecha": dia.strftime("%d/%m/%Y"),
                        "fecha_iso": dia_iso,
                        "empleado_id": emp_id,
                        "Código": td["codigo_empleado"],
                        "Vigilante": td["nombre_empleado"],
                        "Teléfono": td.get("telefono_empleado") or "—",
                        "Localidad": td["localidad"],
                        "Puesto": td["puesto_nombre"],
                        "Horario": f"{td['hora_inicio']}–{td['hora_fin']}",
                        "Clasificación": "✅ Ausencia Justificada" if justif_txt else "🔴 Ausencia No Justificada",
                        "Motivo / Permiso": justif_txt if justif_txt else "No se presentó sin permiso registrado",
                    }
                )

    df_aus = pd.DataFrame(aus_rows)
    df_tard = pd.DataFrame(tard_rows)
    if not df_aus.empty:
        df_aus = df_aus.sort_values(["fecha_iso", "Vigilante"], ascending=[False, True]).reset_index(drop=True)
    if not df_tard.empty:
        df_tard = df_tard.sort_values(["fecha_iso", "Retraso (min)"], ascending=[False, False]).reset_index(drop=True)
    return df_aus, df_tard


def _es_turno_nocturno_fichaje(fr: dict, turno_prog=None) -> bool:
    """
    Determina si un fichaje corresponde a un Turno Normal Nocturno o a un Turno Normal Diurno,
    de forma independiente a si tuvo o no horas extra.
    """
    if turno_prog and str(turno_prog.get("tipo_turno") or "").strip().upper() in ("DIURNO", "NOCTURNO"):
        return str(turno_prog.get("tipo_turno")).strip().upper() == "NOCTURNO"
    if turno_prog and str(turno_prog.get("hora_inicio") or "").strip():
        return clasificar_tipo_turno(str(turno_prog["hora_inicio"]), str(turno_prog.get("hora_fin") or "")) == "NOCTURNO"

    try:
        ent = datetime.fromisoformat(str(fr["entrada"]))
    except Exception:
        return False
    if ent.hour >= 18 or ent.hour < 6:
        return True
    if str(fr.get("estado")) == "CERRADO" and pd.notna(fr.get("salida")) and str(fr.get("salida")).strip():
        try:
            sal = datetime.fromisoformat(str(fr["salida"]))
            if sal.date() > ent.date():
                return True
        except Exception:
            pass
    h_tot = float(fr.get("horas_ordinarias") or 0.0) + float(fr.get("horas_extra") or 0.0)
    h_noc = float(fr.get("horas_nocturnas") or 0.0)
    return (h_tot > 0.0) and (h_noc >= h_tot * 0.45)


def _segmentos_barra_dia(fics_dia: list, descansos_df: pd.DataFrame, turno_prog, habilitar_desc: bool) -> list:
    """
    Devuelve lista de tuplas (left_pct, width_pct, css_class, tooltip) en escala 00:00..24:00,
    separando limpiamente:
      - Turno normal diurno (att-seg-ord, verde)
      - Turno normal nocturno (att-seg-night, morado)
      - Horas extra (att-seg-extra, azul) como tramo separado al final del turno
      - Descansos / pausas (att-seg-break, amarillo) cuando está activado
      - Tardanza (att-seg-late, rojo)
    """
    segs = []
    for fr in fics_dia:
        try:
            ent = datetime.fromisoformat(str(fr["entrada"]))
        except Exception:
            continue
        if str(fr.get("estado")) == "CERRADO" and pd.notna(fr.get("salida")) and str(fr.get("salida")).strip():
            sal = datetime.fromisoformat(str(fr["salida"]))
        else:
            sal = datetime.now() if ent.date() == date.today() else (ent + timedelta(hours=8))

        ini_m = ent.hour * 60 + ent.minute
        fin_m = sal.hour * 60 + sal.minute
        if sal.date() > ent.date() or fin_m <= ini_m:
            fin_m = 24 * 60

        dur_barra_m = max(15, fin_m - ini_m)
        es_noc = _es_turno_nocturno_fichaje(fr, turno_prog)
        h_ext = float(fr.get("horas_extra") or 0.0)
        ext_m = 0
        if h_ext > 0.0 and dur_barra_m > 30:
            ext_m = min(dur_barra_m - 15, max(15, int(round(h_ext * 60))))

        fin_ord_m = max(ini_m + 15, fin_m - ext_m) if ext_m > 0 else fin_m

        # 1. Tramo del turno normal (diurno en verde o nocturno en morado)
        left_ord = max(0.0, min(99.0, (ini_m / 1440.0) * 100.0))
        width_ord = max(1.8, min(100.0 - left_ord, ((fin_ord_m - ini_m) / 1440.0) * 100.0))
        cls_ord = "att-seg-night" if es_noc else "att-seg-ord"
        lbl_ord = "Turno normal nocturno" if es_noc else "Turno normal diurno"
        segs.append((left_ord, width_ord, cls_ord, f"{lbl_ord}: {ent.strftime('%H:%M')}–{sal.strftime('%H:%M')}"))

        # 2. Tramo aparte de horas extra (en azul), inmediatamente después del turno normal
        if ext_m > 0:
            left_ext = max(0.0, min(98.5, (fin_ord_m / 1440.0) * 100.0))
            width_ext = max(1.6, min(100.0 - left_ext, (ext_m / 1440.0) * 100.0))
            segs.append((left_ext, width_ext, "att-seg-extra", f"Horas extra: +{h_ext:.2f} h"))

        # 3. Tramo rojo si hubo tardanza al entrar
        min_t = int(fr.get("minutos_tardanza") or 0) if pd.notna(fr.get("minutos_tardanza")) else 0
        if min_t > 0:
            l_t = max(0.0, ((ini_m - min_t) / 1440.0) * 100.0)
            w_t = max(1.2, (min_t / 1440.0) * 100.0)
            segs.append((l_t, min(w_t, 100.0 - l_t), "att-seg-late", f"Tardanza: {min_t} min"))

        # 4. Tramos amarillos de descansos si está activada la función
        if habilitar_desc and not descansos_df.empty:
            d_f = descansos_df[descansos_df["fichaje_id"] == int(fr["id"])]
            for _, dr in d_f.iterrows():
                try:
                    di = datetime.fromisoformat(str(dr["inicio"]))
                    dfin = datetime.fromisoformat(str(dr["fin"])) if pd.notna(dr.get("fin")) and str(dr.get("fin")).strip() else datetime.now()
                    dm1 = di.hour * 60 + di.minute
                    dm2 = dfin.hour * 60 + dfin.minute
                    if dm2 <= dm1:
                        dm2 = min(1440, dm1 + max(15, int(dr.get("duracion_min") or 15)))
                    l_b = max(0.0, (dm1 / 1440.0) * 100.0)
                    w_b = max(1.4, ((dm2 - dm1) / 1440.0) * 100.0)
                    segs.append((l_b, min(w_b, 100.0 - l_b), "att-seg-break", f"Descanso {di.strftime('%H:%M')}–{dfin.strftime('%H:%M')}"))
                except Exception:
                    pass
    return segs



ESTADOS_SERVICIO_OPS = ["ACTIVO", "SUSPENDIDO", "FINALIZADO"]


def crear_o_actualizar_servicio_puesto(
    puesto_id,
    empresa_id,
    nueva_empresa_nombre: str,
    nombre_puesto: str,
    localidad: str,
    direccion: str,
    contacto_nombre: str,
    contacto_telefono: str,
    tipo_cobertura: str,
    horario_contratado: str,
    vigilantes_requeridos: int,
    supervisor_usuario_id,
    tarifa_cliente_eur: float,
    fecha_inicio_servicio: str,
    fecha_fin_servicio: str,
    condiciones_particulares: str,
    estado_servicio: str,
    codigo_qr: str,
    latitud: float,
    longitud: float,
    radio_metros: float,
) -> tuple:
    nom_c = (nombre_puesto or "").strip()
    loc_c = (localidad or "").strip()
    qr_c = (codigo_qr or "").strip().upper()
    if not nom_c or not loc_c or not qr_c:
        return False, "Nombre del puesto, localidad y código QR son obligatorios.", None

    tar_eur = max(0.01, float(tarifa_cliente_eur or 18.0))
    vig_req = max(1, min(30, int(vigilantes_requeridos or 1)))
    tc_c = tipo_cobertura if tipo_cobertura in COBERTURAS_SERVICIO else "24H_2X12"
    hor_c = (horario_contratado or "").strip() or COBERTURAS_SERVICIO[tc_c]["horario_texto"]
    est_c = estado_servicio if estado_servicio in ESTADOS_SERVICIO_OPS else "ACTIVO"
    sup_v = int(supervisor_usuario_id) if (supervisor_usuario_id is not None and str(supervisor_usuario_id).strip() != "") else None

    conn = get_connection()
    # Resolver o crear empresa cliente
    if empresa_id is None:
        cli_nom = (nueva_empresa_nombre or "").strip()
        if not cli_nom:
            conn.close()
            return False, "Selecciona un cliente existente o escribe el nombre del nuevo cliente.", None
        ex_cli = conn.execute("SELECT id FROM empresas_cliente WHERE lower(nombre) = lower(?)", (cli_nom,)).fetchone()
        if ex_cli:
            emp_cli_id = int(ex_cli["id"])
        else:
            cur_c = conn.execute(
                "INSERT INTO empresas_cliente (nombre, tarifa_hora_facturada) VALUES (?, ?)",
                (cli_nom, tar_eur),
            )
            emp_cli_id = int(cur_c.lastrowid)
    else:
        emp_cli_id = int(empresa_id)

    conn.execute("INSERT OR IGNORE INTO localidades (nombre, descripcion) VALUES (?, '')", (loc_c,))

    if puesto_id is None:
        dup = conn.execute("SELECT id FROM puestos_trabajo WHERE upper(codigo_qr) = upper(?)", (qr_c,)).fetchone()
        if dup:
            conn.close()
            return False, f"Ya existe un puesto con el código QR '{qr_c}'.", None
        cur_p = conn.execute(
            """
            INSERT INTO puestos_trabajo
            (empresa_id, nombre, localidad, latitud, longitud, radio_metros, codigo_qr,
             direccion, contacto_nombre, contacto_telefono, horario_contratado, tipo_cobertura,
             vigilantes_requeridos, supervisor_usuario_id, tarifa_cliente_hora,
             fecha_inicio_servicio, fecha_fin_servicio, condiciones_particulares, estado_servicio)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                emp_cli_id, nom_c, loc_c, float(latitud), float(longitud), float(radio_metros), qr_c,
                (direccion or "").strip(), (contacto_nombre or "").strip(), (contacto_telefono or "").strip(),
                hor_c, tc_c, vig_req, sup_v, tar_eur,
                (fecha_inicio_servicio or "").strip(), (fecha_fin_servicio or "").strip(),
                (condiciones_particulares or "").strip(), est_c,
            ),
        )
        nuevo_pid = int(cur_p.lastrowid)
        conn.commit()
        conn.close()
        return True, f"Puesto / servicio '{nom_c}' creado correctamente.", nuevo_pid
    else:
        dup = conn.execute(
            "SELECT id FROM puestos_trabajo WHERE upper(codigo_qr) = upper(?) AND id != ?",
            (qr_c, int(puesto_id)),
        ).fetchone()
        if dup:
            conn.close()
            return False, f"Ya existe otro puesto con el código QR '{qr_c}'.", None
        conn.execute(
            """
            UPDATE puestos_trabajo
            SET empresa_id = ?, nombre = ?, localidad = ?, latitud = ?, longitud = ?, radio_metros = ?, codigo_qr = ?,
                direccion = ?, contacto_nombre = ?, contacto_telefono = ?, horario_contratado = ?, tipo_cobertura = ?,
                vigilantes_requeridos = ?, supervisor_usuario_id = ?, tarifa_cliente_hora = ?,
                fecha_inicio_servicio = ?, fecha_fin_servicio = ?, condiciones_particulares = ?, estado_servicio = ?
            WHERE id = ?
            """,
            (
                emp_cli_id, nom_c, loc_c, float(latitud), float(longitud), float(radio_metros), qr_c,
                (direccion or "").strip(), (contacto_nombre or "").strip(), (contacto_telefono or "").strip(),
                hor_c, tc_c, vig_req, sup_v, tar_eur,
                (fecha_inicio_servicio or "").strip(), (fecha_fin_servicio or "").strip(),
                (condiciones_particulares or "").strip(), est_c, int(puesto_id),
            ),
        )
        conn.commit()
        conn.close()
        return True, f"Puesto / servicio '{nom_c}' actualizado correctamente.", int(puesto_id)



def guardar_garita_catalogo(
    puesto_id,
    empresa_id: int,
    nombre_puesto: str,
    localidad: str,
    direccion: str,
    contacto_nombre: str,
    contacto_telefono: str,
    supervisor_usuario_id,
    estado_servicio: str,
    codigo_qr: str,
    latitud: float,
    longitud: float,
    radio_metros: float,
) -> tuple:
    """
    Alta o edición del catálogo físico de Garitas / Puestos desde Administración.
    Usa clientes ya registrados en Clientes y Facturación y preserva cobertura, consignas y tarifas al editar.
    """
    nom_c = (nombre_puesto or "").strip()
    loc_c = (localidad or "").strip()
    qr_c = (codigo_qr or "").strip().upper()
    if empresa_id is None:
        return False, "Selecciona un cliente registrado (créalo primero en Clientes y Facturación si es nuevo).", None
    if not nom_c or not loc_c or not qr_c:
        return False, "Nombre de la garita/puesto, localidad y código QR/NFC son obligatorios.", None

    est_c = estado_servicio if estado_servicio in ESTADOS_SERVICIO_OPS else "ACTIVO"
    sup_v = int(supervisor_usuario_id) if (supervisor_usuario_id is not None and str(supervisor_usuario_id).strip() != "") else None

    conn = get_connection()
    cli_row = conn.execute(
        "SELECT id, tarifa_hora_facturada FROM empresas_cliente WHERE id = ?",
        (int(empresa_id),),
    ).fetchone()
    if not cli_row:
        conn.close()
        return False, "El cliente seleccionado no existe.", None

    conn.execute("INSERT OR IGNORE INTO localidades (nombre, descripcion) VALUES (?, '')", (loc_c,))

    if puesto_id is None:
        dup = conn.execute("SELECT id FROM puestos_trabajo WHERE upper(codigo_qr) = upper(?)", (qr_c,)).fetchone()
        if dup:
            conn.close()
            return False, f"Ya existe una garita con el código QR/NFC '{qr_c}'.", None
        hoy_d = date.today()
        tar_heredada = float(cli_row["tarifa_hora_facturada"] or 18.0)
        hor_def = COBERTURAS_SERVICIO["24H_2X12"]["horario_texto"]
        cur_p = conn.execute(
            """
            INSERT INTO puestos_trabajo
            (empresa_id, nombre, localidad, latitud, longitud, radio_metros, codigo_qr,
             direccion, contacto_nombre, contacto_telefono, horario_contratado, tipo_cobertura,
             vigilantes_requeridos, supervisor_usuario_id, tarifa_cliente_hora,
             fecha_inicio_servicio, fecha_fin_servicio, condiciones_particulares, estado_servicio)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '24H_2X12', 1, ?, ?, ?, ?, '', ?)
            """,
            (
                int(empresa_id), nom_c, loc_c, float(latitud), float(longitud), float(radio_metros), qr_c,
                (direccion or "").strip(), (contacto_nombre or "").strip(), (contacto_telefono or "").strip(),
                hor_def, sup_v, tar_heredada,
                hoy_d.isoformat(), (hoy_d + timedelta(days=365)).isoformat(), est_c,
            ),
        )
        nuevo_pid = int(cur_p.lastrowid)
        conn.commit()
        conn.close()
        return True, f"Garita / puesto '{nom_c}' creado en el catálogo. Ya puedes programar su cobertura en Control de Operaciones.", nuevo_pid
    else:
        dup = conn.execute(
            "SELECT id FROM puestos_trabajo WHERE upper(codigo_qr) = upper(?) AND id != ?",
            (qr_c, int(puesto_id)),
        ).fetchone()
        if dup:
            conn.close()
            return False, f"Ya existe otra garita con el código QR/NFC '{qr_c}'.", None
        conn.execute(
            """
            UPDATE puestos_trabajo
            SET empresa_id = ?, nombre = ?, localidad = ?, latitud = ?, longitud = ?, radio_metros = ?, codigo_qr = ?,
                direccion = ?, contacto_nombre = ?, contacto_telefono = ?, supervisor_usuario_id = ?, estado_servicio = ?
            WHERE id = ?
            """,
            (
                int(empresa_id), nom_c, loc_c, float(latitud), float(longitud), float(radio_metros), qr_c,
                (direccion or "").strip(), (contacto_nombre or "").strip(), (contacto_telefono or "").strip(),
                sup_v, est_c, int(puesto_id),
            ),
        )
        conn.commit()
        conn.close()
        return True, f"Ficha física y geocerca de '{nom_c}' actualizada correctamente.", int(puesto_id)


def actualizar_cobertura_operativa_puesto(
    puesto_id: int,
    tipo_cobertura: str,
    horario_contratado: str,
    vigilantes_requeridos: int,
    supervisor_usuario_id,
    estado_servicio: str,
    condiciones_particulares: str,
) -> tuple:
    """Actualiza únicamente cobertura, vigilantes por turno, supervisor, estado y consignas desde Control de Operaciones."""
    tc_c = tipo_cobertura if tipo_cobertura in COBERTURAS_SERVICIO else "24H_2X12"
    if tc_c == "PERSONALIZADO":
        hor_c = (horario_contratado or "").strip()
        if not hor_c:
            return False, "Indica el horario personalizado (ej. 07:00–19:00) cuando el esquema es Personalizado."
    else:
        hor_c = COBERTURAS_SERVICIO[tc_c]["horario_texto"]

    vig_req = max(1, min(30, int(vigilantes_requeridos or 1)))
    est_c = estado_servicio if estado_servicio in ESTADOS_SERVICIO_OPS else "ACTIVO"
    sup_v = int(supervisor_usuario_id) if (supervisor_usuario_id is not None and str(supervisor_usuario_id).strip() != "") else None

    conn = get_connection()
    row = conn.execute("SELECT nombre FROM puestos_trabajo WHERE id = ?", (int(puesto_id),)).fetchone()
    if not row:
        conn.close()
        return False, "El puesto seleccionado no existe."
    conn.execute(
        """
        UPDATE puestos_trabajo
        SET tipo_cobertura = ?, horario_contratado = ?, vigilantes_requeridos = ?,
            supervisor_usuario_id = ?, estado_servicio = ?, condiciones_particulares = ?
        WHERE id = ?
        """,
        (tc_c, hor_c, vig_req, sup_v, est_c, (condiciones_particulares or "").strip(), int(puesto_id)),
    )
    conn.commit()
    conn.close()
    return True, f"Cobertura y consignas de '{row['nombre']}' actualizadas correctamente."

def generar_plantilla_turnos_servicio(
    puesto_id: int,
    dias_semana: list = None,
    tolerancia_min: int = 15,
    creado_por: str = "admin",
) -> tuple:
    """Crea las plazas faltantes (franjas × vigilantes requeridos) del puesto como espacios programados."""
    dias_usar = dias_semana if dias_semana else [0, 1, 2, 3, 4, 5, 6]
    d_str = ",".join(str(int(d)) for d in sorted(set(dias_usar)))
    conn = get_connection()
    pr = conn.execute("SELECT * FROM puestos_trabajo WHERE id = ?", (int(puesto_id),)).fetchone()
    if not pr:
        conn.close()
        return False, "El puesto seleccionado no existe."
    franjas = esquema_franjas_servicio(pr["tipo_cobertura"], pr["horario_contratado"])
    v_req = max(1, int(pr["vigilantes_requeridos"] or 1))
    creados = 0
    for h_ini, h_fin, t_tipo in franjas:
        existentes = conn.execute(
            """
            SELECT COUNT(*) FROM turnos_programados
            WHERE activo = 1 AND puesto_id = ? AND hora_inicio = ? AND hora_fin = ?
              AND TRIM(COALESCE(fecha, '')) = ''
            """,
            (int(puesto_id), h_ini, h_fin),
        ).fetchone()[0]
        faltan = max(0, v_req - int(existentes))
        for k_pl in range(faltan):
            conn.execute(
                """
                INSERT INTO turnos_programados
                (empleado_id, puesto_id, fecha, dias_semana, hora_inicio, hora_fin, tipo_turno,
                 tolerancia_min, requiere_gps, notas, activo, creado_por, estado_asignacion, plaza_num)
                VALUES (NULL, ?, '', ?, ?, ?, ?, ?, 1, 'Plaza generada desde plantilla de cobertura', 1, ?, 'SIN_CUBRIR', ?)
                """,
                (int(puesto_id), d_str, h_ini, h_fin, t_tipo, int(tolerancia_min or 15), creado_por, int(existentes) + k_pl + 1),
            )
            creados += 1
    conn.commit()
    conn.close()
    if creados == 0:
        return True, "El puesto ya tenía todas las plazas de su esquema de cobertura generadas."
    return True, f"Se generaron {creados} plaza(s) de cobertura para '{pr['nombre']}'. Ahora puedes asignar vigilantes en el Tablero."


def asignar_o_sustituir_turno_operacion(
    turno_id,
    puesto_id: int,
    nuevo_empleado_id: int,
    fecha_objetivo: date,
    hora_inicio: str,
    hora_fin: str,
    solo_ese_dia: bool,
    nota: str,
    creado_por: str,
    tolerancia_min: int = 15,
) -> tuple:
    """
    Asigna o sustituye un vigilante en un turno existente o en un hueco vacante detectado.
    - Si `turno_id` es None: crea el turno (puntual para `fecha_objetivo` o recurrente L–D).
    - Si `turno_id` existe y `solo_ese_dia=True` sobre un turno recurrente: crea un turno puntual
      de sustitución para `fecha_objetivo` sin dañar el resto de la semana.
    - Si `solo_ese_dia=False`: actualiza directamente el turno en `turnos_programados`.
    """
    h_ini_c = str(hora_inicio).strip()[:5]
    h_fin_c = str(hora_fin).strip()[:5]
    tt_c = clasificar_tipo_turno(h_ini_c, h_fin_c)
    emp_new = int(nuevo_empleado_id)
    nota_c = (nota or "").strip()

    conn = get_connection()
    if turno_id is None:
        conn.execute(
            """
            INSERT INTO turnos_programados
            (empleado_id, puesto_id, fecha, dias_semana, hora_inicio, hora_fin, tipo_turno,
             tolerancia_min, requiere_gps, notas, activo, creado_por, estado_asignacion, plaza_num)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, 1, ?, 'ASIGNADO', 1)
            """,
            (
                emp_new,
                int(puesto_id),
                fecha_objetivo.isoformat() if solo_ese_dia else "",
                "" if solo_ese_dia else "0,1,2,3,4,5,6",
                h_ini_c,
                h_fin_c,
                tt_c,
                int(tolerancia_min or 15),
                nota_c or "Asignado desde Tablero de Operaciones",
                creado_por or "admin",
            ),
        )
        conn.commit()
        conn.close()
        return True, "Vigilante asignado correctamente al espacio vacante."

    tr = conn.execute("SELECT * FROM turnos_programados WHERE id = ?", (int(turno_id),)).fetchone()
    if not tr:
        conn.close()
        return False, "El turno seleccionado ya no existe."

    es_recurrente = (str(tr["fecha"] or "").strip() == "")
    emp_prev = tr["empleado_id"]
    if solo_ese_dia and es_recurrente and emp_prev is not None and int(emp_prev) != emp_new:
        # Sustitución puntual solo para `fecha_objetivo`: no sobrescribe el patrón del resto de la semana
        conn.execute(
            """
            INSERT INTO turnos_programados
            (empleado_id, puesto_id, fecha, dias_semana, hora_inicio, hora_fin, tipo_turno,
             tolerancia_min, requiere_gps, notas, activo, creado_por,
             estado_asignacion, sustituye_a_empleado_id, plaza_num)
            VALUES (?, ?, ?, '', ?, ?, ?, ?, ?, ?, 1, ?, 'SUSTITUCION', ?, ?)
            """,
            (
                emp_new,
                int(tr["puesto_id"]),
                fecha_objetivo.isoformat(),
                tr["hora_inicio"],
                tr["hora_fin"],
                tr["tipo_turno"] or tt_c,
                int(tr["tolerancia_min"] or tolerancia_min or 15),
                int(tr["requiere_gps"] or 1),
                nota_c or f"Sustitución puntual del {fecha_objetivo.strftime('%d/%m/%Y')}",
                creado_por or "admin",
                int(emp_prev),
                int(tr["plaza_num"] or 1),
            ),
        )
        # Resolver alerta activa si existía para el titular ese día
        conn.execute(
            """
            UPDATE alertas_ausencia_log
            SET estado = 'ATENDIDA', atendida_por = ?, fecha_atencion = ?, nota = ?
            WHERE empleado_id = ? AND fecha = ? AND estado = 'ACTIVA'
            """,
            (creado_por or "admin", datetime.now().isoformat(timespec="seconds"), "Cubierto mediante sustitución", int(emp_prev), fecha_objetivo.isoformat()),
        )
        conn.commit()
        conn.close()
        return True, f"Sustitución puntual aplicada solo para el {fecha_objetivo.strftime('%d/%m/%Y')}."

    nuevo_est = "SUSTITUCION" if (emp_prev is not None and int(emp_prev) != emp_new) else "ASIGNADO"
    sust_id = int(emp_prev) if (emp_prev is not None and int(emp_prev) != emp_new) else tr["sustituye_a_empleado_id"]
    conn.execute(
        """
        UPDATE turnos_programados
        SET empleado_id = ?, estado_asignacion = ?, sustituye_a_empleado_id = ?,
            notas = CASE WHEN TRIM(?) != '' THEN ? ELSE notas END
        WHERE id = ?
        """,
        (emp_new, nuevo_est, sust_id, nota_c, nota_c, int(turno_id)),
    )
    conn.commit()
    conn.close()
    return True, "Asignación de vigilante actualizada correctamente."


def quitar_asignacion_turno_operacion(turno_id: int) -> tuple:
    conn = get_connection()
    tr = conn.execute("SELECT id FROM turnos_programados WHERE id = ?", (int(turno_id),)).fetchone()
    if not tr:
        conn.close()
        return False, "El turno seleccionado no existe."
    conn.execute(
        "UPDATE turnos_programados SET empleado_id = NULL, estado_asignacion = 'SIN_CUBRIR' WHERE id = ?",
        (int(turno_id),),
    )
    conn.commit()
    conn.close()
    return True, "Vigilante desasignado. El espacio quedó marcado como SIN CUBRIR."


def ponchar_admin_desde_operaciones(
    empleado_id: int,
    puesto_id: int,
    accion: str,
    jornada_estandar_h: float,
    factor_hora_extra: float,
    plus_nocturnidad: float,
    actor_nombre: str,
) -> tuple:
    """Permite a Administración/Supervisión registrar entrada o salida de un vigilante desde el Tablero."""
    conn = get_connection()
    ab = conn.execute(
        "SELECT id, entrada FROM fichajes WHERE empleado_id = ? AND estado = 'ABIERTO' ORDER BY id DESC LIMIT 1",
        (int(empleado_id),),
    ).fetchone()

    if accion == "ENTRADA":
        if ab:
            conn.close()
            return False, "Este vigilante ya tiene un turno abierto actualmente."
        pr = conn.execute("SELECT latitud, longitud FROM puestos_trabajo WHERE id = ?", (int(puesto_id),)).fetchone()
        if not pr:
            conn.close()
            return False, "El puesto seleccionado no existe."
        ahora_dt = datetime.now()
        ahora_iso = ahora_dt.isoformat(timespec="seconds")
        conn.execute(
            """
            INSERT INTO fichajes
            (empleado_id, puesto_id, entrada, lat_entrada, lon_entrada, distancia_m,
             en_geocerca, origen_marcaje, modo_red, minutos_descanso, minutos_tardanza,
             estado, corregido_por, motivo_correccion)
            VALUES (?, ?, ?, ?, ?, 0.0, 1, 'CONTROL_OPERACIONES', 'PORTAL_WEB', 0, 0, 'ABIERTO', ?, 'Entrada registrada por Control de Operaciones')
            """,
            (int(empleado_id), int(puesto_id), ahora_iso, float(pr["latitud"]), float(pr["longitud"]), actor_nombre),
        )
        conn.execute(
            """
            UPDATE alertas_ausencia_log
            SET estado = 'ATENDIDA', atendida_por = ?, fecha_atencion = ?
            WHERE empleado_id = ? AND fecha = ? AND estado = 'ACTIVA'
            """,
            (actor_nombre, ahora_iso, int(empleado_id), ahora_dt.date().isoformat()),
        )
        conn.commit()
        conn.close()
        return True, f"Entrada registrada en vivo ({ahora_dt.strftime('%H:%M')}) por {actor_nombre}."
    else:
        if not ab:
            conn.close()
            return False, "Este vigilante no tiene ningún turno abierto para cerrar."
        fid = int(ab["id"])
        ent_dt = datetime.fromisoformat(str(ab["entrada"]))
        conn.close()
        sal_dt = datetime.now()
        if sal_dt <= ent_dt:
            sal_dt = ent_dt + timedelta(minutes=1)
        ok_s, res_s = cerrar_ponche_salida_completo(
            fichaje_id=fid,
            salida_dt=sal_dt,
            jornada_estandar_h=jornada_estandar_h,
            factor_hora_extra=factor_hora_extra,
            plus_nocturnidad=plus_nocturnidad,
        )
        if ok_s:
            return True, f"Salida registrada ({sal_dt.strftime('%H:%M')}). Ord: {res_s['horas_ordinarias']:.1f}h · Extra: {res_s['horas_extra']:.1f}h."
        return False, str(res_s)


def listar_vigilantes_disponibles_para_fecha(
    empleados_df_in: pd.DataFrame,
    permisos_df_in: pd.DataFrame,
    turnos_df_in: pd.DataFrame,
    fecha_obj: date,
    excluir_emp_id=None,
) -> pd.DataFrame:
    """Devuelve empleados activos sin permiso aprobado ese día e indica si ya tienen otro turno ese día."""
    if empleados_df_in.empty:
        return pd.DataFrame()
    df_e = empleados_df_in.copy()
    if "estado_laboral" in df_e.columns:
        df_e = df_e[df_e["estado_laboral"].fillna("Activo") == "Activo"]
    if excluir_emp_id is not None:
        df_e = df_e[df_e["id"] != int(excluir_emp_id)]

    # Excluir quienes tienen permiso/vacación/baja APROBADO en fecha_obj
    aus_ids = set()
    if not permisos_df_in.empty:
        ap = permisos_df_in[permisos_df_in["estado"] == "APROBADO"].copy()
        if not ap.empty:
            fi = pd.to_datetime(ap["fecha_inicio"], errors="coerce").dt.date
            ff = pd.to_datetime(ap["fecha_fin"], errors="coerce").dt.date
            aus_ids = set(ap[(fi <= fecha_obj) & (ff >= fecha_obj)]["empleado_id"].astype(int).tolist())
    df_e = df_e[~df_e["id"].isin(aus_ids)].copy()

    # Marcar si ya tiene turno asignado ese día (para alertar posible doblaje / horas extra)
    ocupados_hoy = {}
    if not turnos_df_in.empty:
        for _, tr in turnos_df_in.iterrows():
            if pd.isna(tr.get("empleado_id")):
                continue
            if turno_aplica_en_fecha(tr.to_dict(), fecha_obj):
                eid = int(tr["empleado_id"])
                ocupados_hoy[eid] = f"{tr['hora_inicio']}–{tr['hora_fin']} ({tr['puesto_nombre']})"
    df_e["disponibilidad_tag"] = df_e["id"].apply(
        lambda eid: f"⚠️ Con turno {ocupados_hoy[int(eid)]} (doblaje)" if int(eid) in ocupados_hoy else "✅ Libre"
    )
    df_e["_orden"] = df_e["id"].apply(lambda eid: 1 if int(eid) in ocupados_hoy else 0)
    return df_e.sort_values(["_orden", "nombre"]).reset_index(drop=True)


def evaluar_tablero_operaciones_semana(
    puestos_df_in: pd.DataFrame,
    turnos_df_in: pd.DataFrame,
    fichajes_df_in: pd.DataFrame,
    permisos_df_in: pd.DataFrame,
    alertas_df_in: pd.DataFrame,
    lunes_semana: date,
    jornada_estandar_h: float = 12.0,
    ahora_dt: datetime = None,
) -> dict:
    """
    Construye el estado completo de cobertura semanal (Puesto × 7 días) estilo Command Station:
    - Detecta turnos cubiertos, en vivo, horas adicionales, no llegadas, sustituciones necesarias
      y espacios vacantes (tanto `SIN_CUBRIR` explícitos como franjas faltantes en servicios 24h).
    """
    ref_now = ahora_dt or datetime.now()
    hoy_d = ref_now.date()
    dias_sem = [lunes_semana + timedelta(days=i) for i in range(7)]

    # Indexar fichajes por (empleado_id, puesto_id, fecha_iso) y turnos abiertos globales por empleado
    fic_dia_map = {}
    abiertos_por_emp = {}
    if not fichajes_df_in.empty:
        for _, fr in fichajes_df_in.iterrows():
            f_iso = str(fr.get("entrada") or "")[:10]
            eid = int(fr["empleado_id"])
            pid = int(fr["puesto_id"])
            if f_iso:
                fic_dia_map.setdefault((eid, pid, f_iso), []).append(fr.to_dict())
                fic_dia_map.setdefault((eid, None, f_iso), []).append(fr.to_dict())
            if str(fr.get("estado")) == "ABIERTO":
                abiertos_por_emp[eid] = fr.to_dict()

    # Permisos aprobados
    perm_ap = pd.DataFrame()
    if not permisos_df_in.empty:
        perm_ap = permisos_df_in[permisos_df_in["estado"] == "APROBADO"].copy()
        if not perm_ap.empty:
            perm_ap["_fi"] = pd.to_datetime(perm_ap["fecha_inicio"], errors="coerce").dt.date
            perm_ap["_ff"] = pd.to_datetime(perm_ap["fecha_fin"], errors="coerce").dt.date

    # Alertas activas de ausencia indexadas por (empleado_id, fecha_iso)
    alertas_act_map = {}
    if not alertas_df_in.empty:
        for _, ar in alertas_df_in[alertas_df_in["estado"] == "ACTIVA"].iterrows():
            alertas_act_map[(int(ar["empleado_id"]), str(ar["fecha"])[:10])] = ar.to_dict()

    matriz = {}
    lista_huecos = []
    lista_sustituciones = []
    lista_extras = []
    lista_no_llegaron = []
    puestos_cubiertos_set = set()
    puestos_con_hueco_set = set()

    for _, pr in puestos_df_in.iterrows():
        pid = int(pr["id"])
        matriz[pid] = {}
        franjas_req = esquema_franjas_servicio(pr.get("tipo_cobertura"), pr.get("horario_contratado"))
        v_req = max(1, int(pr.get("vigilantes_requeridos") or 1))
        tp_puesto = turnos_df_in[turnos_df_in["puesto_id"] == pid] if not turnos_df_in.empty else pd.DataFrame()

        puesto_ok_semana = True
        for d_i in dias_sem:
            d_iso = d_i.isoformat()
            bloques_celda = []

            # Turnos programados aplicables ese día en este puesto
            aplicables = []
            if not tp_puesto.empty:
                for _, tr in tp_puesto.iterrows():
                    td = tr.to_dict()
                    if turno_aplica_en_fecha(td, d_i):
                        aplicables.append(td)

            # Si hay una sustitución puntual ese día para cierto empleado titular, ocultar el turno recurrente del titular ese día
            sustituidos_hoy = {
                int(t["sustituye_a_empleado_id"])
                for t in aplicables
                if str(t.get("fecha") or "").strip() == d_iso and pd.notna(t.get("sustituye_a_empleado_id"))
            }
            aplicables_eff = [
                t for t in aplicables
                if not (
                    str(t.get("fecha") or "").strip() == ""
                    and pd.notna(t.get("empleado_id"))
                    and int(t["empleado_id"]) in sustituidos_hoy
                )
            ]

            # Contar cobertura por franja horaria (hora_inicio, hora_fin)
            cubiertos_por_franja = {}
            for td in aplicables_eff:
                tid = int(td["id"])
                h_ini = str(td["hora_inicio"])
                h_fin = str(td["hora_fin"])
                t_tipo = str(td.get("tipo_turno") or clasificar_tipo_turno(h_ini, h_fin)).upper()
                es_vacante = (td.get("empleado_id") is None) or pd.isna(td.get("empleado_id")) or (str(td.get("estado_asignacion") or "") == "SIN_CUBRIR")

                if es_vacante:
                    puesto_ok_semana = False
                    puestos_con_hueco_set.add(pid)
                    blk = {
                        "uid": f"tp_{tid}_{d_iso}",
                        "turno_id": tid,
                        "puesto_id": pid,
                        "puesto_nombre": pr["nombre"],
                        "empresa_nombre": pr["empresa_nombre"],
                        "localidad": pr["localidad"],
                        "fecha": d_i,
                        "fecha_iso": d_iso,
                        "empleado_id": None,
                        "empleado_nombre": "SIN CUBRIR",
                        "hora_inicio": h_ini,
                        "hora_fin": h_fin,
                        "tipo_turno": t_tipo,
                        "estado_visual": "SIN_CUBRIR",
                        "css_class": "ops-st-open",
                        "badge": "⚠️ Vacante",
                        "detalle": "Espacio sin personal asignado",
                    }
                    bloques_celda.append(blk)
                    lista_huecos.append(blk)
                    cubiertos_por_franja[(h_ini, h_fin)] = cubiertos_por_franja.get((h_ini, h_fin), 0) + 1
                    continue

                eid = int(td["empleado_id"])
                enom = str(td.get("nombre_empleado") or f"Emp #{eid}")
                est_lab = str(td.get("estado_laboral_empleado") or "Activo")
                emp_act = int(td.get("empleado_activo") if pd.notna(td.get("empleado_activo")) else 1)

                # Verificar permiso aprobado / estado laboral que exija sustitución
                motivo_sust = ""
                if emp_act == 0 or est_lab in ("De baja", "Suspendido", "Desvinculado"):
                    motivo_sust = f"Estado laboral: {est_lab}"
                elif not perm_ap.empty:
                    mp = perm_ap[(perm_ap["empleado_id"] == eid) & (perm_ap["_fi"] <= d_i) & (perm_ap["_ff"] >= d_i)]
                    if not mp.empty:
                        motivo_sust = f"Permiso aprobado: {mp.iloc[0]['tipo_permiso']}"

                fics_hoy = fic_dia_map.get((eid, pid, d_iso), []) or fic_dia_map.get((eid, None, d_iso), [])
                ab_emp = abiertos_por_emp.get(eid)
                en_servicio_ahora = (
                    d_i == hoy_d
                    and ab_emp is not None
                    and int(ab_emp["puesto_id"]) == pid
                )
                min_esp_t = calcular_minutos_esperados_turno(h_ini, h_fin)
                horas_extra_det = 0.0
                if en_servicio_ahora:
                    ent_ab = datetime.fromisoformat(str(ab_emp["entrada"]))
                    min_curso = max(0, int((ref_now - ent_ab).total_seconds() // 60))
                    if min_curso > max(min_esp_t, int(round(jornada_estandar_h * 60))):
                        horas_extra_det = round((min_curso - min_esp_t) / 60.0, 2)
                for fr_d in fics_hoy:
                    if float(fr_d.get("horas_extra") or 0.0) > 0.0:
                        horas_extra_det = max(horas_extra_det, float(fr_d["horas_extra"]))

                alerta_no_llego = (eid, d_iso) in alertas_act_map

                # Determinar estado visual y color
                if motivo_sust:
                    est_v = "SUSTITUCION"
                    css_c = "ops-st-subst"
                    badge_s = "🔄 Sustituir"
                    det_s = motivo_sust
                    puesto_ok_semana = False
                elif alerta_no_llego:
                    est_v = "NO_LLEGO"
                    css_c = "ops-st-late"
                    badge_s = "🚨 No llegó"
                    det_s = f"Sin ponche tras tolerancia ({td.get('tolerancia_min', 15)} min)"
                    puesto_ok_semana = False
                elif horas_extra_det > 0.0:
                    est_v = "HORAS_EXTRA"
                    css_c = "ops-st-extra"
                    badge_s = f"⚡ +{horas_extra_det:.1f}h extra"
                    det_s = "Trabajando / cerró con horas adicionales"
                elif en_servicio_ahora:
                    est_v = "EN_SERVICIO"
                    css_c = "ops-st-live"
                    badge_s = "• En puesto"
                    det_s = f"En servicio desde {str(ab_emp['entrada'])[11:16]}"
                elif any(str(fx.get("estado")) == "CERRADO" for fx in fics_hoy):
                    est_v = "CUBIERTO"
                    css_c = "ops-st-ok"
                    badge_s = "✓ Cumplido"
                    det_s = "Turno completado y liquidado"
                else:
                    est_v = "PROGRAMADO"
                    css_c = "ops-st-prog"
                    badge_s = "🟣 Noct." if t_tipo == "NOCTURNO" else "🟢 Diurno"
                    if str(td.get("estado_asignacion") or "") == "SUSTITUCION":
                        badge_s = "🔄 Relevo"
                    det_s = "Turno programado cubierto"

                blk = {
                    "uid": f"tp_{tid}_{d_iso}",
                    "turno_id": tid,
                    "puesto_id": pid,
                    "puesto_nombre": pr["nombre"],
                    "empresa_nombre": pr["empresa_nombre"],
                    "localidad": pr["localidad"],
                    "fecha": d_i,
                    "fecha_iso": d_iso,
                    "empleado_id": eid,
                    "empleado_nombre": enom,
                    "empleado_telefono": str(td.get("telefono_empleado") or ""),
                    "hora_inicio": h_ini,
                    "hora_fin": h_fin,
                    "tipo_turno": t_tipo,
                    "estado_visual": est_v,
                    "css_class": css_c,
                    "badge": badge_s,
                    "detalle": det_s,
                    "horas_extra": horas_extra_det,
                    "en_servicio": en_servicio_ahora,
                }
                bloques_celda.append(blk)
                if est_v == "SUSTITUCION":
                    lista_sustituciones.append(blk)
                elif est_v == "NO_LLEGO":
                    lista_no_llegaron.append(blk)
                elif est_v == "HORAS_EXTRA":
                    lista_extras.append(blk)

                # Sumar a cobertura de franjas requeridas (por tipo o coincidencia exacta)
                matched_key = None
                for fh1, fh2, ftt in franjas_req:
                    if fh1 == h_ini and fh2 == h_fin:
                        matched_key = (fh1, fh2)
                        break
                if matched_key is None:
                    for fh1, fh2, ftt in franjas_req:
                        if ftt == t_tipo and cubiertos_por_franja.get((fh1, fh2), 0) < v_req:
                            matched_key = (fh1, fh2)
                            break
                if matched_key is not None:
                    cubiertos_por_franja[matched_key] = cubiertos_por_franja.get(matched_key, 0) + 1

            # Detectar huecos implícitos (espacios sin personal asignado según horario contratado, ej. 24h)
            if str(pr.get("estado_servicio") or "ACTIVO").upper() == "ACTIVO":
                for idx_f, (fh1, fh2, ftt) in enumerate(franjas_req):
                    ya_cub = cubiertos_por_franja.get((fh1, fh2), 0)
                    faltan_pl = max(0, v_req - ya_cub)
                    for k_vac in range(faltan_pl):
                        puesto_ok_semana = False
                        puestos_con_hueco_set.add(pid)
                        blk_v = {
                            "uid": f"vac_{pid}_{d_iso}_{idx_f}_{k_vac}",
                            "turno_id": None,
                            "puesto_id": pid,
                            "puesto_nombre": pr["nombre"],
                            "empresa_nombre": pr["empresa_nombre"],
                            "localidad": pr["localidad"],
                            "fecha": d_i,
                            "fecha_iso": d_iso,
                            "empleado_id": None,
                            "empleado_nombre": "SIN CUBRIR",
                            "hora_inicio": fh1,
                            "hora_fin": fh2,
                            "tipo_turno": ftt,
                            "estado_visual": "SIN_CUBRIR",
                            "css_class": "ops-st-open",
                            "badge": "⚠️ Sin cubrir",
                            "detalle": f"Falta asignar vigilancia ({'Nocturno' if ftt == 'NOCTURNO' else 'Diurno'})",
                        }
                        bloques_celda.append(blk_v)
                        lista_huecos.append(blk_v)

            bloques_celda.sort(key=lambda b: (b["hora_inicio"], 0 if b["estado_visual"] != "SIN_CUBRIR" else 1))
            matriz[pid][d_iso] = bloques_celda

        if puesto_ok_semana and str(pr.get("estado_servicio") or "ACTIVO").upper() == "ACTIVO":
            puestos_cubiertos_set.add(pid)

    return {
        "dias": dias_sem,
        "matriz": matriz,
        "huecos": lista_huecos,
        "sustituciones": lista_sustituciones,
        "extras": lista_extras,
        "no_llegaron": lista_no_llegaron,
        "puestos_cubiertos": len(puestos_cubiertos_set),
        "puestos_con_hueco": len(puestos_con_hueco_set),
    }




def cargar_nominas_corridas() -> pd.DataFrame:
    conn = get_connection()
    df_nc = pd.read_sql_query("SELECT * FROM nominas_corridas ORDER BY id DESC", conn)
    conn.close()
    return df_nc


def cargar_nomina_detalle(nomina_id=None, empleado_id=None) -> pd.DataFrame:
    conn = get_connection()
    conds = []
    params = []
    if nomina_id is not None:
        conds.append("d.nomina_id = ?")
        params.append(int(nomina_id))
    if empleado_id is not None:
        conds.append("d.empleado_id = ?")
        params.append(int(empleado_id))
    where_s = ("WHERE " + " AND ".join(conds)) if conds else ""
    df_nd = pd.read_sql_query(
        f"""
        SELECT d.*,
               e.codigo AS codigo_empleado, e.nombre AS nombre_empleado,
               COALESCE(e.cedula, '') AS cedula_empleado,
               COALESCE(e.cargo, 'Vigilante de Seguridad') AS cargo_empleado,
               nc.codigo AS codigo_nomina, nc.periodo_clave, nc.periodo_nombre,
               nc.fecha_inicio, nc.fecha_fin, nc.frecuencia, nc.moneda_codigo,
               nc.tasa_aplicada, nc.perfil_legal, nc.estado AS estado_nomina, nc.fecha_cierre
        FROM nominas_detalle d
        JOIN empleados e ON d.empleado_id = e.id
        JOIN nominas_corridas nc ON d.nomina_id = nc.id
        {where_s}
        ORDER BY d.nomina_id DESC, e.nombre ASC
        """,
        conn,
        params=params,
    )
    conn.close()
    return df_nd


def cargar_nomina_novedades() -> pd.DataFrame:
    conn = get_connection()
    df_nv = pd.read_sql_query(
        """
        SELECT n.*, e.codigo AS codigo_empleado, e.nombre AS nombre_empleado
        FROM nomina_novedades n
        JOIN empleados e ON n.empleado_id = e.id
        ORDER BY CASE WHEN n.estado = 'PENDIENTE' THEN 0 WHEN n.estado = 'APROBADA' THEN 1 ELSE 2 END, n.id DESC
        """,
        conn,
    )
    conn.close()
    return df_nv


def cargar_anticipos_prestamos(empleado_id=None) -> pd.DataFrame:
    conn = get_connection()
    where_s = "WHERE a.empleado_id = ?" if empleado_id is not None else ""
    params = (int(empleado_id),) if empleado_id is not None else ()
    df_ap = pd.read_sql_query(
        f"""
        SELECT a.*, e.codigo AS codigo_empleado, e.nombre AS nombre_empleado, e.telefono AS telefono_empleado
        FROM anticipos_prestamos a
        JOIN empleados e ON a.empleado_id = e.id
        {where_s}
        ORDER BY CASE WHEN a.estado = 'PENDIENTE' THEN 0 WHEN a.estado = 'APROBADO' THEN 1 ELSE 2 END, a.id DESC
        """,
        conn,
        params=params,
    )
    conn.close()
    return df_ap


def cargar_movimientos_anticipo(anticipo_id: int) -> pd.DataFrame:
    conn = get_connection()
    df_m = pd.read_sql_query(
        """
        SELECT m.*, nc.codigo AS codigo_nomina, nc.periodo_nombre
        FROM anticipos_prestamos_movimientos m
        LEFT JOIN nominas_corridas nc ON m.nomina_id = nc.id
        WHERE m.anticipo_id = ?
        ORDER BY m.id DESC
        """,
        conn,
        params=(int(anticipo_id),),
    )
    conn.close()
    return df_m


def saldo_pendiente_anticipos_empleado(empleado_id: int) -> float:
    conn = get_connection()
    val = conn.execute(
        "SELECT COALESCE(SUM(saldo_pendiente_eur), 0.0) FROM anticipos_prestamos WHERE empleado_id = ? AND estado = 'APROBADO'",
        (int(empleado_id),),
    ).fetchone()[0]
    conn.close()
    return round(float(val or 0.0), 2)


def crear_anticipo_prestamo(
    empleado_id: int,
    tipo: str,
    monto_total_eur: float,
    num_cuotas: int,
    cuota_fija_eur: float,
    motivo: str,
    solicitado_por: str,
    aprobar_directo: bool = False,
    aprobado_por: str = "",
) -> tuple:
    t_up = "PRESTAMO" if str(tipo).upper().startswith("PR") else "ANTICIPO"
    monto = round(float(monto_total_eur or 0.0), 2)
    if monto <= 0:
        return False, "El monto debe ser mayor que cero."
    cuotas = max(1, min(36, int(num_cuotas or 1)))
    cuota_v = round(float(cuota_fija_eur or 0.0), 2)
    if cuota_v <= 0:
        cuota_v = round(monto / cuotas, 2)
    cuota_v = min(monto, cuota_v)

    ahora_iso = datetime.now().isoformat(timespec="seconds")
    pref = "PRE" if t_up == "PRESTAMO" else "ANT"
    cod = f"{pref}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    est = "APROBADO" if aprobar_directo else "PENDIENTE"

    conn = get_connection()
    conn.execute(
        """
        INSERT INTO anticipos_prestamos
        (codigo, empleado_id, tipo, monto_total_eur, num_cuotas, cuota_fija_eur,
         monto_pagado_eur, saldo_pendiente_eur, fecha_solicitud, fecha_aprobacion,
         estado, motivo, solicitado_por, aprobado_por, nota_aprobacion)
        VALUES (?, ?, ?, ?, ?, ?, 0.0, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            cod,
            int(empleado_id),
            t_up,
            monto,
            cuotas,
            cuota_v,
            monto,
            ahora_iso,
            ahora_iso if aprobar_directo else None,
            est,
            (motivo or "").strip() or f"Solicitud de {t_up.lower()}",
            solicitado_por or "Usuario",
            aprobado_por if aprobar_directo else "",
            "Aprobado directamente en Finanzas" if aprobar_directo else "",
        ),
    )
    conn.commit()
    conn.close()
    etq = "Préstamo" if t_up == "PRESTAMO" else "Anticipo"
    if aprobar_directo:
        return True, f"{etq} ({cod}) registrado y aprobado. Se descontará automáticamente en nómina."
    return True, f"Solicitud de {etq.lower()} ({cod}) enviada. Queda pendiente de aprobación por Finanzas/Administración."


def resolver_anticipo_prestamo(
    anticipo_id: int,
    aprobar: bool,
    num_cuotas_final: int,
    cuota_fija_eur_final: float,
    nota: str,
    aprobado_por: str,
) -> tuple:
    conn = get_connection()
    row = conn.execute("SELECT * FROM anticipos_prestamos WHERE id = ?", (int(anticipo_id),)).fetchone()
    if not row:
        conn.close()
        return False, "El registro no existe."
    if row["estado"] != "PENDIENTE":
        conn.close()
        return False, "Esta solicitud ya fue resuelta."
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    if not aprobar:
        conn.execute(
            "UPDATE anticipos_prestamos SET estado = 'RECHAZADO', fecha_aprobacion = ?, aprobado_por = ?, nota_aprobacion = ? WHERE id = ?",
            (ahora_iso, aprobado_por, (nota or "").strip(), int(anticipo_id)),
        )
        conn.commit()
        conn.close()
        return True, "Solicitud rechazada."

    monto = float(row["monto_total_eur"])
    cuotas = max(1, min(36, int(num_cuotas_final or row["num_cuotas"] or 1)))
    cuota_v = round(float(cuota_fija_eur_final or 0.0), 2)
    if cuota_v <= 0:
        cuota_v = round(monto / cuotas, 2)
    cuota_v = min(monto, cuota_v)
    conn.execute(
        """
        UPDATE anticipos_prestamos
        SET estado = 'APROBADO', num_cuotas = ?, cuota_fija_eur = ?,
            fecha_aprobacion = ?, aprobado_por = ?, nota_aprobacion = ?
        WHERE id = ?
        """,
        (cuotas, cuota_v, ahora_iso, aprobado_por, (nota or "").strip(), int(anticipo_id)),
    )
    conn.commit()
    conn.close()
    return True, f"Solicitud {row['codigo']} aprobada ({cuotas} cuota(s))."


def registrar_abono_manual_anticipo(anticipo_id: int, monto_eur: float, nota: str, actor: str) -> tuple:
    m = round(float(monto_eur or 0.0), 2)
    if m <= 0:
        return False, "El abono debe ser mayor que cero."
    conn = get_connection()
    row = conn.execute("SELECT * FROM anticipos_prestamos WHERE id = ?", (int(anticipo_id),)).fetchone()
    if not row or row["estado"] != "APROBADO":
        conn.close()
        return False, "Solo se pueden abonar anticipos/préstamos en estado APROBADO."
    saldo_act = float(row["saldo_pendiente_eur"])
    abono_ef = min(saldo_act, m)
    nuevo_pag = round(float(row["monto_pagado_eur"]) + abono_ef, 2)
    nuevo_saldo = round(max(0.0, saldo_act - abono_ef), 2)
    nuevo_est = "SALDADO" if nuevo_saldo <= 0.01 else "APROBADO"
    conn.execute(
        "UPDATE anticipos_prestamos SET monto_pagado_eur = ?, saldo_pendiente_eur = ?, estado = ? WHERE id = ?",
        (nuevo_pag, nuevo_saldo, nuevo_est, int(anticipo_id)),
    )
    conn.execute(
        """
        INSERT INTO anticipos_prestamos_movimientos
        (anticipo_id, nomina_id, fecha, monto_eur, saldo_resultante_eur, nota, registrado_por)
        VALUES (?, NULL, ?, ?, ?, ?, ?)
        """,
        (int(anticipo_id), datetime.now().isoformat(timespec="seconds"), abono_ef, nuevo_saldo, (nota or "").strip() or "Abono manual registrado", actor),
    )
    conn.commit()
    conn.close()
    return True, f"Abono registrado. Nuevo saldo pendiente: {nuevo_saldo:.2f} (base)."


def crear_nomina_novedad(
    empleado_id: int,
    fecha_obj: date,
    tipo: str,
    concepto: str,
    monto_eur: float,
    motivo: str,
    registrado_por: str,
    aprobar_directo: bool = False,
    aprobado_por: str = "",
) -> tuple:
    t_up = "DESCUENTO" if str(tipo).upper().startswith("DESC") else "BONIFICACION"
    c_clean = (concepto or "").strip()
    m = round(float(monto_eur or 0.0), 2)
    if not c_clean or m <= 0:
        return False, "Concepto y monto mayor que cero son obligatorios."
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO nomina_novedades
        (empleado_id, fecha, tipo, concepto, monto_eur, estado, motivo, registrado_por, aprobado_por, fecha_registro)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            int(empleado_id),
            fecha_obj.isoformat(),
            t_up,
            c_clean,
            m,
            "APROBADA" if aprobar_directo else "PENDIENTE",
            (motivo or "").strip(),
            registrado_por,
            aprobado_por if aprobar_directo else "",
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    conn.commit()
    conn.close()
    return True, f"{'Descuento autorizado' if t_up == 'DESCUENTO' else 'Bonificación'} registrado correctamente."


def resolver_nomina_novedad(novedad_id: int, aprobar: bool, actor: str) -> None:
    conn = get_connection()
    conn.execute(
        "UPDATE nomina_novedades SET estado = ?, aprobado_por = ? WHERE id = ? AND estado = 'PENDIENTE'",
        ("APROBADA" if aprobar else "RECHAZADA", actor, int(novedad_id)),
    )
    conn.commit()
    conn.close()


def cargar_cumplimiento_legal(periodo_clave: str) -> pd.DataFrame:
    conn = get_connection()
    df_cl = pd.read_sql_query(
        "SELECT * FROM cumplimiento_legal_pagos WHERE periodo_clave = ? ORDER BY id ASC",
        conn,
        params=(str(periodo_clave),),
    )
    conn.close()
    return df_cl


def sincronizar_cumplimiento_legal_periodo(
    periodo_clave: str,
    perfil_legal: str,
    tot_afp: float,
    tot_sfs: float,
    tot_isr: float,
    tot_patronal: float,
) -> pd.DataFrame:
    perf = "RD" if str(perfil_legal).upper() == "RD" else "ES"
    if perf == "RD":
        items = [
            ("AFP", "AFP (Fondo de Pensiones)", round(tot_afp + tot_patronal * 0.436, 2)),
            ("SFS", "SFS (Seguro Familiar de Salud)", round(tot_sfs + tot_patronal * 0.435, 2)),
            ("ISR", "ISR (Retención DGII)", round(tot_isr, 2)),
            ("SRL", "SRL (Riesgos Laborales)", round(tot_patronal * 0.068, 2)),
            ("INFOTEP", "INFOTEP (1% Patronal)", round(tot_patronal * 0.061, 2)),
        ]
    else:
        items = [
            ("SS_EMP", "Seguridad Social Empresa", round(tot_patronal * 0.85, 2)),
            ("SS_TRAB", "Seguridad Social Trabajador", round(tot_afp, 2)),
            ("IRPF", "Retención IRPF (Mod. 111)", round(tot_isr, 2)),
            ("CONT_PROF", "Contingencias Profesionales", round(tot_patronal * 0.10, 2)),
            ("FOGASA", "Formación y FOGASA", round(tot_patronal * 0.05, 2)),
        ]
    conn = get_connection()
    for cod, etq, monto in items:
        ex = conn.execute(
            "SELECT id, estado FROM cumplimiento_legal_pagos WHERE periodo_clave = ? AND concepto = ?",
            (periodo_clave, cod),
        ).fetchone()
        if not ex:
            conn.execute(
                """
                INSERT INTO cumplimiento_legal_pagos
                (periodo_clave, concepto, etiqueta, monto_eur, estado)
                VALUES (?, ?, ?, ?, 'PENDIENTE')
                """,
                (periodo_clave, cod, etq, float(monto)),
            )
        elif ex["estado"] != "PAGADO":
            conn.execute(
                "UPDATE cumplimiento_legal_pagos SET etiqueta = ?, monto_eur = ? WHERE id = ?",
                (etq, float(monto), ex["id"]),
            )
    conn.commit()
    conn.close()
    return cargar_cumplimiento_legal(periodo_clave)


def actualizar_estado_cumplimiento_legal(cumplimiento_id: int, pagado: bool, actor: str) -> None:
    conn = get_connection()
    conn.execute(
        """
        UPDATE cumplimiento_legal_pagos
        SET estado = ?, fecha_pago = ?, actualizado_por = ?
        WHERE id = ?
        """,
        (
            "PAGADO" if pagado else "PENDIENTE",
            date.today().isoformat() if pagado else None,
            actor,
            int(cumplimiento_id),
        ),
    )
    conn.commit()
    conn.close()


def verificar_pre_cierre_nomina(fecha_ini: date, fecha_fin: date) -> dict:
    f1 = fecha_ini.isoformat()
    f2 = fecha_fin.isoformat()
    conn = get_connection()
    abiertos = conn.execute(
        """
        SELECT f.id, e.nombre AS empleado, p.nombre AS puesto, f.entrada
        FROM fichajes f
        JOIN empleados e ON f.empleado_id = e.id
        JOIN puestos_trabajo p ON f.puesto_id = p.id
        WHERE f.estado = 'ABIERTO' AND substr(f.entrada, 1, 10) >= ? AND substr(f.entrada, 1, 10) <= ?
        """,
        (f1, f2),
    ).fetchall()

    cor_pend = conn.execute(
        """
        SELECT s.id, e.nombre AS empleado, s.tipo_solicitud, s.entrada_propuesta
        FROM solicitudes_correccion_ponche s
        JOIN empleados e ON s.empleado_id = e.id
        WHERE s.estado = 'PENDIENTE' AND substr(s.entrada_propuesta, 1, 10) >= ? AND substr(s.entrada_propuesta, 1, 10) <= ?
        """,
        (f1, f2),
    ).fetchall()

    al_act = conn.execute(
        """
        SELECT a.id, e.nombre AS empleado, p.nombre AS puesto, a.fecha, a.hora_esperada
        FROM alertas_ausencia_log a
        JOIN empleados e ON a.empleado_id = e.id
        JOIN puestos_trabajo p ON a.puesto_id = p.id
        WHERE a.estado = 'ACTIVA' AND a.fecha >= ? AND a.fecha <= ?
        """,
        (f1, f2),
    ).fetchall()

    nov_pend = conn.execute(
        """
        SELECT n.id, e.nombre AS empleado, n.tipo, n.concepto, n.monto_eur
        FROM nomina_novedades n
        JOIN empleados e ON n.empleado_id = e.id
        WHERE n.estado = 'PENDIENTE' AND n.fecha >= ? AND n.fecha <= ?
        """,
        (f1, f2),
    ).fetchall()

    ant_pend = conn.execute(
        """
        SELECT a.id, a.codigo, e.nombre AS empleado, a.tipo, a.monto_total_eur
        FROM anticipos_prestamos a
        JOIN empleados e ON a.empleado_id = e.id
        WHERE a.estado = 'PENDIENTE'
        """
    ).fetchall()
    conn.close()

    bloq_asist = len(abiertos) + len(cor_pend) + len(al_act)
    bloq_extra = len(nov_pend) + len(ant_pend)
    return {
        "turnos_abiertos": [dict(r) for r in abiertos],
        "correcciones_pendientes": [dict(r) for r in cor_pend],
        "alertas_ausencia_activas": [dict(r) for r in al_act],
        "novedades_pendientes": [dict(r) for r in nov_pend],
        "anticipos_pendientes": [dict(r) for r in ant_pend],
        "bloqueos_asistencia": bloq_asist,
        "bloqueos_extraordinarios": bloq_extra,
        "sin_bloqueos": (bloq_asist == 0 and bloq_extra == 0),
    }


def previsualizar_calculo_nomina(
    fecha_ini: date,
    fecha_fin: date,
    frecuencia: str,
    cfg: dict,
) -> pd.DataFrame:
    f1 = fecha_ini.isoformat()
    f2 = fecha_fin.isoformat()
    factor_per = 0.5 if "Quincenal" in str(frecuencia) else 1.0

    conn = get_connection()
    emps = conn.execute(
        """
        SELECT id, codigo, nombre, COALESCE(cedula, '') AS cedula,
               COALESCE(cargo, 'Vigilante de Seguridad') AS cargo,
               COALESCE(banco_nombre, '') AS banco_nombre,
               COALESCE(cuenta_bancaria, '') AS cuenta_bancaria,
               tarifa_hora_base
        FROM empleados
        WHERE activo = 1
        ORDER BY codigo ASC
        """
    ).fetchall()

    fics = conn.execute(
        """
        SELECT empleado_id, substr(entrada, 1, 10) AS dia_iso,
               horas_ordinarias, horas_extra, horas_nocturnas,
               pago_ordinario, pago_extra, pago_nocturno
        FROM fichajes
        WHERE estado = 'CERRADO' AND substr(entrada, 1, 10) >= ? AND substr(entrada, 1, 10) <= ?
        """,
        (f1, f2),
    ).fetchall()

    novs = conn.execute(
        """
        SELECT id, empleado_id, tipo, concepto, monto_eur
        FROM nomina_novedades
        WHERE estado = 'APROBADA' AND fecha >= ? AND fecha <= ?
        """,
        (f1, f2),
    ).fetchall()

    ants = conn.execute(
        """
        SELECT id, codigo, empleado_id, tipo, cuota_fija_eur, saldo_pendiente_eur
        FROM anticipos_prestamos
        WHERE estado = 'APROBADO' AND saldo_pendiente_eur > 0.005
        ORDER BY id ASC
        """
    ).fetchall()
    conn.close()

    fic_by_emp = {}
    for fr in fics:
        fic_by_emp.setdefault(int(fr["empleado_id"]), []).append(dict(fr))

    nov_by_emp = {}
    for nr in novs:
        nov_by_emp.setdefault(int(nr["empleado_id"]), []).append(dict(nr))

    ant_by_emp = {}
    for ar in ants:
        ant_by_emp.setdefault(int(ar["empleado_id"]), []).append(dict(ar))

    filas = []
    for er in emps:
        eid = int(er["id"])
        f_list = fic_by_emp.get(eid, [])
        n_list = nov_by_emp.get(eid, [])
        a_list = ant_by_emp.get(eid, [])

        dias_t = len({r["dia_iso"] for r in f_list})
        h_ord = round(sum(float(r["horas_ordinarias"] or 0.0) for r in f_list), 2)
        h_ext = round(sum(float(r["horas_extra"] or 0.0) for r in f_list), 2)
        h_noc = round(sum(float(r["horas_nocturnas"] or 0.0) for r in f_list), 2)

        s_base = round(sum(float(r["pago_ordinario"] or 0.0) for r in f_list), 2)
        p_ext = round(sum(float(r["pago_extra"] or 0.0) for r in f_list), 2)
        p_noc = round(sum(float(r["pago_nocturno"] or 0.0) for r in f_list), 2)

        bonos = round(sum(float(n["monto_eur"]) for n in n_list if n["tipo"] == "BONIFICACION"), 2)
        descs_aut = round(sum(float(n["monto_eur"]) for n in n_list if n["tipo"] == "DESCUENTO"), 2)
        total_dev = round(s_base + p_ext + p_noc + bonos, 2)

        leg = calcular_deducciones_legales_empleado(
            total_devengado_eur=total_dev,
            pct_afp_ss=cfg["pct_ded_afp_ss"],
            pct_sfs_salud=cfg["pct_ded_sfs_salud"],
            pct_isr_irpf=cfg["pct_ded_isr_irpf"],
            pct_otras_legales=cfg["pct_ded_otras_legales"],
            pct_aporte_patronal=cfg["pct_aporte_patronal"],
            usar_escala_isr_rd=cfg["nomina_usar_escala_isr_rd"],
            tasa_moneda=cfg["tasa_moneda"],
            moneda_codigo=cfg["moneda_codigo"],
            factor_periodo=factor_per,
        )

        disponible_para_ant = max(0.0, total_dev - leg["total_legales"] - descs_aut)
        desc_ant = 0.0
        desc_pre = 0.0
        plan_cuotas = []
        for a_item in a_list:
            if disponible_para_ant <= 0.01:
                break
            cuota_obj = min(float(a_item["cuota_fija_eur"]), float(a_item["saldo_pendiente_eur"]), disponible_para_ant)
            cuota_obj = round(max(0.0, cuota_obj), 2)
            if cuota_obj > 0:
                if a_item["tipo"] == "ANTICIPO":
                    desc_ant = round(desc_ant + cuota_obj, 2)
                else:
                    desc_pre = round(desc_pre + cuota_obj, 2)
                disponible_para_ant = round(max(0.0, disponible_para_ant - cuota_obj), 2)
                plan_cuotas.append((int(a_item["id"]), cuota_obj))

        tot_ded = round(leg["total_legales"] + descs_aut + desc_ant + desc_pre, 2)
        neto = round(max(0.0, total_dev - tot_ded), 2)

        filas.append(
            {
                "empleado_id": eid,
                "codigo_empleado": er["codigo"],
                "nombre_empleado": er["nombre"],
                "cedula_empleado": er["cedula"],
                "cargo_empleado": er["cargo"],
                "banco_snapshot": er["banco_nombre"],
                "cuenta_snapshot": er["cuenta_bancaria"],
                "dias_trabajados": dias_t,
                "horas_ordinarias": h_ord,
                "horas_extra": h_ext,
                "horas_nocturnas": h_noc,
                "sueldo_base": s_base,
                "pago_horas_extra": p_ext,
                "recargo_nocturno": p_noc,
                "bonificaciones": bonos,
                "total_devengado": total_dev,
                "deduccion_ss_afp": leg["deduccion_ss_afp"],
                "deduccion_salud_sfs": leg["deduccion_salud_sfs"],
                "deduccion_isr_irpf": leg["deduccion_isr_irpf"],
                "otras_deducciones_legales": leg["otras_deducciones_legales"],
                "descuentos_autorizados": descs_aut,
                "descuento_anticipos": desc_ant,
                "descuento_prestamos": desc_pre,
                "total_deducciones": tot_ded,
                "aporte_patronal": leg["aporte_patronal"],
                "salario_neto": neto,
                "novedades_ids": [int(n["id"]) for n in n_list],
                "plan_cuotas": plan_cuotas,
            }
        )
    return pd.DataFrame(filas)


def generar_nomina_definitiva(
    periodo_nombre: str,
    periodo_clave: str,
    fecha_ini: date,
    fecha_fin: date,
    frecuencia: str,
    cfg: dict,
    asistencia_revisada: bool,
    pagos_extra_revisados: bool,
    revisado_por: str,
    notas: str = "",
) -> tuple:
    if not asistencia_revisada or not pagos_extra_revisados:
        return False, "Bloqueo de seguridad: debes confirmar la revisión de novedades de asistencia y de pagos extraordinarios antes de emitir la nómina definitiva.", None

    pre = verificar_pre_cierre_nomina(fecha_ini, fecha_fin)
    if not pre["sin_bloqueos"]:
        det = []
        if pre["bloqueos_asistencia"] > 0:
            det.append(f"{pre['bloqueos_asistencia']} novedad(es) de asistencia sin resolver")
        if pre["bloqueos_extraordinarios"] > 0:
            det.append(f"{pre['bloqueos_extraordinarios']} pago(s)/anticipo(s) pendiente(s) de aprobación")
        return False, "No se puede generar la nómina definitiva: " + " y ".join(det) + ".", None

    df_calc = previsualizar_calculo_nomina(fecha_ini, fecha_fin, frecuencia, cfg)
    if df_calc.empty or float(df_calc["total_devengado"].sum()) <= 0.0:
        return False, "No hay turnos cerrados ni ingresos devengados en este rango de fechas para generar nómina.", None

    ahora_iso = datetime.now().isoformat(timespec="seconds")
    cod_nom = f"NOM-{periodo_clave.replace('-', '')}-{datetime.now().strftime('%H%M%S')}"
    tot_bruto = round(float(df_calc["total_devengado"].sum()), 2)
    tot_pat = round(float(df_calc["aporte_patronal"].sum()), 2)
    tot_coste = round(tot_bruto + tot_pat, 2)
    tot_ded = round(float(df_calc["total_deducciones"].sum()), 2)
    tot_neto = round(float(df_calc["salario_neto"].sum()), 2)

    conn = get_connection()
    cur = conn.execute(
        """
        INSERT INTO nominas_corridas
        (codigo, periodo_clave, periodo_nombre, fecha_inicio, fecha_fin, frecuencia,
         moneda_codigo, tasa_aplicada, perfil_legal, total_empleados, total_bruto,
         total_aportes_empresa, total_coste_empresa, total_deducciones, total_neto,
         estado, asistencia_revisada, pagos_extra_revisados, revisado_por,
         fecha_creacion, fecha_cierre, notas)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'COMPLETADA', 1, 1, ?, ?, ?, ?)
        """,
        (
            cod_nom,
            periodo_clave,
            periodo_nombre,
            fecha_ini.isoformat(),
            fecha_fin.isoformat(),
            frecuencia,
            cfg["moneda_codigo"],
            float(cfg["tasa_moneda"]),
            cfg["nomina_perfil_legal"],
            len(df_calc),
            tot_bruto,
            tot_pat,
            tot_coste,
            tot_ded,
            tot_neto,
            revisado_por,
            ahora_iso,
            ahora_iso,
            (notas or "").strip(),
        ),
    )
    nom_id = int(cur.lastrowid)

    for _, r in df_calc.iterrows():
        conn.execute(
            """
            INSERT INTO nominas_detalle
            (nomina_id, empleado_id, dias_trabajados, horas_ordinarias, horas_extra, horas_nocturnas,
             sueldo_base, pago_horas_extra, recargo_nocturno, bonificaciones, total_devengado,
             deduccion_ss_afp, deduccion_salud_sfs, deduccion_isr_irpf, otras_deducciones_legales,
             descuentos_autorizados, descuento_anticipos, descuento_prestamos, total_deducciones,
             aporte_patronal, salario_neto, comprobante_generado, banco_snapshot, cuenta_snapshot)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (
                nom_id, int(r["empleado_id"]), int(r["dias_trabajados"]),
                float(r["horas_ordinarias"]), float(r["horas_extra"]), float(r["horas_nocturnas"]),
                float(r["sueldo_base"]), float(r["pago_horas_extra"]), float(r["recargo_nocturno"]),
                float(r["bonificaciones"]), float(r["total_devengado"]),
                float(r["deduccion_ss_afp"]), float(r["deduccion_salud_sfs"]),
                float(r["deduccion_isr_irpf"]), float(r["otras_deducciones_legales"]),
                float(r["descuentos_autorizados"]), float(r["descuento_anticipos"]),
                float(r["descuento_prestamos"]), float(r["total_deducciones"]),
                float(r["aporte_patronal"]), float(r["salario_neto"]),
                str(r["banco_snapshot"] or ""), str(r["cuenta_snapshot"] or ""),
            ),
        )
        for nid in r["novedades_ids"]:
            conn.execute(
                "UPDATE nomina_novedades SET estado = 'APLICADA', nomina_id = ? WHERE id = ?",
                (nom_id, int(nid)),
            )
        for aid, cuota_desc in r["plan_cuotas"]:
            a_row = conn.execute("SELECT monto_pagado_eur, saldo_pendiente_eur FROM anticipos_prestamos WHERE id = ?", (aid,)).fetchone()
            if a_row:
                n_pag = round(float(a_row["monto_pagado_eur"]) + float(cuota_desc), 2)
                n_sal = round(max(0.0, float(a_row["saldo_pendiente_eur"]) - float(cuota_desc)), 2)
                n_est = "SALDADO" if n_sal <= 0.01 else "APROBADO"
                conn.execute(
                    "UPDATE anticipos_prestamos SET monto_pagado_eur = ?, saldo_pendiente_eur = ?, estado = ? WHERE id = ?",
                    (n_pag, n_sal, n_est, aid),
                )
                conn.execute(
                    """
                    INSERT INTO anticipos_prestamos_movimientos
                    (anticipo_id, nomina_id, fecha, monto_eur, saldo_resultante_eur, nota, registrado_por)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (aid, nom_id, ahora_iso, float(cuota_desc), n_sal, f"Descuento automático nómina {cod_nom}", revisado_por),
                )

    conn.commit()
    conn.close()

    sincronizar_cumplimiento_legal_periodo(
        periodo_clave=periodo_clave,
        perfil_legal=cfg["nomina_perfil_legal"],
        tot_afp=float(df_calc["deduccion_ss_afp"].sum()),
        tot_sfs=float(df_calc["deduccion_salud_sfs"].sum()),
        tot_isr=float(df_calc["deduccion_isr_irpf"].sum()),
        tot_patronal=tot_pat,
    )
    return True, f"Nómina definitiva {cod_nom} ({periodo_nombre}) generada con {len(df_calc)} comprobantes de pago.", nom_id



ESTADOS_FACTURA_CRM = ["BORRADOR", "PENDIENTE", "IMPAGA", "VENCIDA", "PARCIAL", "PAGADA"]
ESTADOS_CONTRATO_CRM = ["BORRADOR", "PENDIENTE", "ENVIADO", "RECHAZADO", "ACEPTADO", "VENCIDO"]
ESTADOS_RECLAMACION_CRM = ["ABIERTA", "EN_SEGUIMIENTO", "RESUELTA", "ESCALADA"]
METODOS_PAGO_CRM = ["Transferencia Bancaria", "Cheque", "Efectivo", "Tarjeta Empresarial", "Depósito Bancario"]


def sincronizar_estados_facturas_vencidas() -> int:
    """Marca automáticamente como VENCIDA cualquier factura no pagada cuya fecha de vencimiento ya pasó."""
    hoy_iso = date.today().isoformat()
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT id, fecha_vencimiento, total_factura, monto_pagado, saldo_pendiente, estado
        FROM facturas_emitidas
        WHERE estado NOT IN ('BORRADOR', 'PAGADA')
        """
    ).fetchall()
    actualizadas = 0
    for r in rows:
        tot = float(r["total_factura"] or 0.0)
        pag = float(r["monto_pagado"] or 0.0)
        sal = round(max(0.0, tot - pag), 2)
        est_act = str(r["estado"] or "IMPAGA").upper()
        fv = str(r["fecha_vencimiento"] or "").strip()[:10]
        if sal <= 0.01:
            nuevo_est = "PAGADA"
            sal = 0.0
        elif fv and fv < hoy_iso:
            nuevo_est = "VENCIDA"
        elif pag > 0.01:
            nuevo_est = "PARCIAL"
        elif est_act == "VENCIDA":
            nuevo_est = "IMPAGA"
        else:
            nuevo_est = est_act

        if nuevo_est != est_act or abs(sal - float(r["saldo_pendiente"] or 0.0)) >= 0.01:
            conn.execute(
                "UPDATE facturas_emitidas SET estado = ?, saldo_pendiente = ? WHERE id = ?",
                (nuevo_est, sal, int(r["id"])),
            )
            actualizadas += 1
    conn.commit()
    conn.close()
    return actualizadas


def cargar_contratos_clientes() -> pd.DataFrame:
    conn = get_connection()
    df_c = pd.read_sql_query(
        """
        SELECT ct.*, ec.nombre AS empresa_cliente, COALESCE(ec.rnc_cif, '') AS rnc_cif
        FROM contratos_clientes ct
        JOIN empresas_cliente ec ON ct.empresa_cliente_id = ec.id
        ORDER BY ct.id DESC
        """,
        conn,
    )
    conn.close()
    return df_c


def cargar_pagos_clientes() -> pd.DataFrame:
    conn = get_connection()
    df_p = pd.read_sql_query(
        """
        SELECT pg.*, fa.numero_factura, ec.nombre AS empresa_cliente
        FROM pagos_clientes pg
        JOIN facturas_emitidas fa ON pg.factura_id = fa.id
        JOIN empresas_cliente ec ON pg.empresa_cliente_id = ec.id
        ORDER BY pg.fecha_pago DESC, pg.id DESC
        """,
        conn,
    )
    conn.close()
    return df_p


def cargar_reclamaciones_clientes() -> pd.DataFrame:
    conn = get_connection()
    df_r = pd.read_sql_query(
        """
        SELECT rc.*, ec.nombre AS empresa_cliente, COALESCE(ec.telefono, '') AS telefono_cliente,
               COALESCE(fa.numero_factura, 'General') AS numero_factura
        FROM reclamaciones_clientes rc
        JOIN empresas_cliente ec ON rc.empresa_cliente_id = ec.id
        LEFT JOIN facturas_emitidas fa ON rc.factura_id = fa.id
        ORDER BY CASE WHEN rc.estado IN ('ABIERTA', 'ESCALADA', 'EN_SEGUIMIENTO') THEN 0 ELSE 1 END, rc.id DESC
        """,
        conn,
    )
    conn.close()
    return df_r


def obtener_facturas_vencidas_resumen() -> pd.DataFrame:
    """Devuelve DataFrame con las facturas vencidas activas y días de retraso."""
    sincronizar_estados_facturas_vencidas()
    conn = get_connection()
    df_v = pd.read_sql_query(
        """
        SELECT fa.*, ec.nombre AS empresa_cliente, COALESCE(ec.telefono, '') AS telefono_cliente,
               COALESCE(ec.contacto_facturacion, '') AS contacto_facturacion,
               COALESCE(ec.email_facturacion, '') AS email_facturacion
        FROM facturas_emitidas fa
        JOIN empresas_cliente ec ON fa.empresa_cliente_id = ec.id
        WHERE fa.estado = 'VENCIDA' AND COALESCE(fa.saldo_pendiente, 0) > 0.01
        ORDER BY fa.fecha_vencimiento ASC
        """,
        conn,
    )
    conn.close()
    if not df_v.empty:
        hoy_d = date.today()
        def _dias_v(s):
            try:
                return max(0, (hoy_d - date.fromisoformat(str(s)[:10])).days)
            except Exception:
                return 0
        df_v["dias_vencida"] = df_v["fecha_vencimiento"].apply(_dias_v)
    return df_v


def guardar_cliente_crm(
    cliente_id,
    nombre: str,
    razon_social: str,
    rnc_cif: str,
    direccion_fiscal: str,
    email_facturacion: str,
    telefono: str,
    contacto_facturacion: str,
    tarifa_hora_eur: float,
    dia_facturacion: int,
    dias_credito: int,
    moneda_preferida: str,
    iva_defecto: float,
    estado: str,
    notas: str,
) -> tuple:
    nom_c = (nombre or "").strip()
    if len(nom_c) < 2:
        return False, "El nombre comercial del cliente es obligatorio."
    tar_v = max(0.01, float(tarifa_hora_eur or 18.0))
    dia_f = max(1, min(28, int(dia_facturacion or 1)))
    d_cred = max(0, min(180, int(dias_credito or 30)))
    iva_v = max(0.0, min(35.0, float(iva_defecto or 0.0)))
    est_v = "INACTIVO" if str(estado).upper() == "INACTIVO" else "ACTIVO"
    mon_p = moneda_preferida if moneda_preferida in MONEDAS_DISPONIBLES else "DOP"

    conn = get_connection()
    if cliente_id is None:
        dup = conn.execute("SELECT id FROM empresas_cliente WHERE lower(nombre) = lower(?)", (nom_c,)).fetchone()
        if dup:
            conn.close()
            return False, f"Ya existe un cliente registrado con el nombre '{nom_c}'."
        conn.execute(
            """
            INSERT INTO empresas_cliente
            (nombre, tarifa_hora_facturada, razon_social, rnc_cif, direccion_fiscal,
             email_facturacion, telefono, contacto_facturacion, dia_facturacion, dias_credito,
             moneda_preferida, iva_defecto, estado, fecha_alta, notas)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                nom_c, tar_v, (razon_social or nom_c).strip(), (rnc_cif or "").strip(),
                (direccion_fiscal or "").strip(), (email_facturacion or "").strip(),
                (telefono or "").strip(), (contacto_facturacion or "").strip(),
                dia_f, d_cred, mon_p, iva_v, est_v, date.today().isoformat(), (notas or "").strip(),
            ),
        )
        conn.commit()
        conn.close()
        return True, f"Cliente '{nom_c}' creado correctamente y disponible en todo el portal."
    else:
        dup = conn.execute(
            "SELECT id FROM empresas_cliente WHERE lower(nombre) = lower(?) AND id != ?",
            (nom_c, int(cliente_id)),
        ).fetchone()
        if dup:
            conn.close()
            return False, f"Ya existe otro cliente llamado '{nom_c}'."
        conn.execute(
            """
            UPDATE empresas_cliente
            SET nombre = ?, tarifa_hora_facturada = ?, razon_social = ?, rnc_cif = ?,
                direccion_fiscal = ?, email_facturacion = ?, telefono = ?,
                contacto_facturacion = ?, dia_facturacion = ?, dias_credito = ?,
                moneda_preferida = ?, iva_defecto = ?, estado = ?, notas = ?
            WHERE id = ?
            """,
            (
                nom_c, tar_v, (razon_social or nom_c).strip(), (rnc_cif or "").strip(),
                (direccion_fiscal or "").strip(), (email_facturacion or "").strip(),
                (telefono or "").strip(), (contacto_facturacion or "").strip(),
                dia_f, d_cred, mon_p, iva_v, est_v, (notas or "").strip(), int(cliente_id),
            ),
        )
        conn.commit()
        conn.close()
        return True, f"Ficha fiscal y comercial de '{nom_c}' actualizada correctamente."


def guardar_contrato_cliente(
    contrato_id,
    codigo: str,
    empresa_cliente_id: int,
    titulo: str,
    modalidad_cobro: str,
    tarifa_acordada_eur: float,
    horas_mensuales_base: float,
    monto_mensual_fijo_eur: float,
    dia_facturacion: int,
    dias_credito: int,
    iva_pct: float,
    fecha_inicio: date,
    fecha_fin: date,
    estado: str,
    notas: str,
    creado_por: str,
) -> tuple:
    cod_c = (codigo or "").strip().upper()
    tit_c = (titulo or "").strip()
    if not cod_c or not tit_c:
        return False, "Código y título del contrato son obligatorios."
    if fecha_fin < fecha_inicio:
        return False, "La fecha de fin del contrato no puede ser anterior a la fecha de inicio."
    mod_c = modalidad_cobro if modalidad_cobro in ("HORAS_REALES", "MENSUAL_FIJO", "HORAS_CONTRATADAS") else "HORAS_REALES"
    est_c = estado if estado in ESTADOS_CONTRATO_CRM else "ACEPTADO"

    conn = get_connection()
    if contrato_id is None:
        if conn.execute("SELECT id FROM contratos_clientes WHERE upper(codigo) = upper(?)", (cod_c,)).fetchone():
            conn.close()
            return False, f"Ya existe un contrato con el código '{cod_c}'."
        conn.execute(
            """
            INSERT INTO contratos_clientes
            (codigo, empresa_cliente_id, titulo, modalidad_cobro, tarifa_acordada_eur,
             horas_mensuales_base, monto_mensual_fijo_eur, dia_facturacion, dias_credito,
             iva_pct, fecha_inicio, fecha_fin, estado, notas, creado_por, fecha_creacion)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cod_c, int(empresa_cliente_id), tit_c, mod_c, float(tarifa_acordada_eur),
                float(horas_mensuales_base), float(monto_mensual_fijo_eur),
                max(1, min(28, int(dia_facturacion))), max(0, int(dias_credito)),
                float(iva_pct), fecha_inicio.isoformat(), fecha_fin.isoformat(),
                est_c, (notas or "").strip(), creado_por, datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        conn.close()
        return True, f"Contrato {cod_c} registrado correctamente."
    else:
        conn.execute(
            """
            UPDATE contratos_clientes
            SET codigo = ?, empresa_cliente_id = ?, titulo = ?, modalidad_cobro = ?,
                tarifa_acordada_eur = ?, horas_mensuales_base = ?, monto_mensual_fijo_eur = ?,
                dia_facturacion = ?, dias_credito = ?, iva_pct = ?, fecha_inicio = ?,
                fecha_fin = ?, estado = ?, notas = ?
            WHERE id = ?
            """,
            (
                cod_c, int(empresa_cliente_id), tit_c, mod_c, float(tarifa_acordada_eur),
                float(horas_mensuales_base), float(monto_mensual_fijo_eur),
                max(1, min(28, int(dia_facturacion))), max(0, int(dias_credito)),
                float(iva_pct), fecha_inicio.isoformat(), fecha_fin.isoformat(),
                est_c, (notas or "").strip(), int(contrato_id),
            ),
        )
        conn.commit()
        conn.close()
        return True, f"Contrato {cod_c} actualizado correctamente."


def emitir_factura_crm(
    numero_factura: str,
    empresa_cliente_id: int,
    fecha_emision: date,
    fecha_vencimiento: date,
    concepto: str,
    horas_facturadas: float,
    tarifa_hora: float,
    iva_pct: float,
    moneda_codigo: str,
    tasa_aplicada: float,
    estado_inicial: str = "IMPAGA",
    periodo_clave: str = "",
    contrato_id=None,
    origen: str = "MANUAL",
    notas: str = "",
    subtotal_override=None,
) -> tuple:
    num_c = (numero_factura or "").strip().upper()
    if not num_c:
        return False, "El número de factura es obligatorio."
    est_c = estado_inicial if estado_inicial in ESTADOS_FACTURA_CRM else "IMPAGA"
    sub = round(float(subtotal_override), 2) if subtotal_override is not None else round(float(horas_facturadas) * float(tarifa_hora), 2)
    iva_imp = round(sub * (float(iva_pct) / 100.0), 2)
    tot = round(sub + iva_imp, 2)
    if est_c == "PAGADA":
        pag_ini, sal_ini = tot, 0.0
    else:
        pag_ini, sal_ini = 0.0, tot
        if est_c != "BORRADOR" and fecha_vencimiento < date.today():
            est_c = "VENCIDA"

    conn = get_connection()
    if conn.execute("SELECT id FROM facturas_emitidas WHERE upper(numero_factura) = upper(?)", (num_c,)).fetchone():
        conn.close()
        return False, f"Ya existe una factura con el número '{num_c}'."
    conn.execute(
        """
        INSERT INTO facturas_emitidas
        (numero_factura, empresa_cliente_id, fecha_emision, fecha_vencimiento, concepto,
         horas_facturadas, tarifa_hora, subtotal, iva_pct, iva_importe, total_factura,
         monto_pagado, saldo_pendiente, moneda_codigo, tasa_aplicada, estado,
         periodo_clave, contrato_id, origen, notas)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            num_c, int(empresa_cliente_id), fecha_emision.isoformat(), fecha_vencimiento.isoformat(),
            (concepto or "Servicios de vigilancia y seguridad física").strip(),
            round(float(horas_facturadas), 2), round(float(tarifa_hora), 2),
            sub, round(float(iva_pct), 2), iva_imp, tot,
            pag_ini, sal_ini, moneda_codigo, float(tasa_aplicada or 1.0),
            est_c, (periodo_clave or "").strip(),
            int(contrato_id) if contrato_id is not None else None,
            origen, (notas or "").strip(),
        ),
    )
    conn.commit()
    conn.close()
    return True, f"Factura {num_c} emitida correctamente."


def actualizar_estado_factura_crm(factura_id: int, nuevo_estado: str) -> tuple:
    if nuevo_estado not in ESTADOS_FACTURA_CRM:
        return False, "Estado de factura no válido."
    conn = get_connection()
    row = conn.execute("SELECT total_factura, monto_pagado FROM facturas_emitidas WHERE id = ?", (int(factura_id),)).fetchone()
    if not row:
        conn.close()
        return False, "Factura no encontrada."
    tot = float(row["total_factura"] or 0.0)
    pag = float(row["monto_pagado"] or 0.0)
    if nuevo_estado == "PAGADA":
        pag = tot
        sal = 0.0
    else:
        sal = round(max(0.0, tot - pag), 2)
    conn.execute(
        "UPDATE facturas_emitidas SET estado = ?, monto_pagado = ?, saldo_pendiente = ? WHERE id = ?",
        (nuevo_estado, pag, sal, int(factura_id)),
    )
    conn.commit()
    conn.close()
    return True, f"Estado actualizado a {nuevo_estado}."


def registrar_pago_factura_crm(
    factura_id: int,
    fecha_pago: date,
    monto_recibido: float,
    metodo_pago: str,
    referencia: str,
    notas: str,
    registrado_por: str,
) -> tuple:
    m_rec = round(float(monto_recibido or 0.0), 2)
    if m_rec <= 0:
        return False, "El importe recibido debe ser mayor que cero."
    conn = get_connection()
    fa = conn.execute("SELECT * FROM facturas_emitidas WHERE id = ?", (int(factura_id),)).fetchone()
    if not fa:
        conn.close()
        return False, "La factura seleccionada no existe."
    tot = float(fa["total_factura"] or 0.0)
    pag_prev = float(fa["monto_pagado"] or 0.0)
    sal_prev = round(max(0.0, tot - pag_prev), 2)
    if sal_prev <= 0.01:
        conn.close()
        return False, "Esta factura ya se encuentra pagada en su totalidad."

    abono = min(sal_prev, m_rec)
    nuevo_pag = round(pag_prev + abono, 2)
    nuevo_sal = round(max(0.0, tot - nuevo_pag), 2)
    fv = str(fa["fecha_vencimiento"] or "")[:10]
    if nuevo_sal <= 0.01:
        nuevo_est = "PAGADA"
        nuevo_sal = 0.0
    elif fv and fv < date.today().isoformat():
        nuevo_est = "VENCIDA"
    else:
        nuevo_est = "PARCIAL"

    ref_c = (referencia or "").strip() or f"PAG-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    conn.execute(
        """
        INSERT INTO pagos_clientes
        (referencia, factura_id, empresa_cliente_id, fecha_pago, monto_recibido,
         moneda_codigo, tasa_aplicada, metodo_pago, notas, registrado_por, fecha_registro)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ref_c, int(factura_id), int(fa["empresa_cliente_id"]), fecha_pago.isoformat(),
            abono, str(fa["moneda_codigo"] or "DOP"), float(fa["tasa_aplicada"] or 1.0),
            metodo_pago, (notas or "").strip(), registrado_por,
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    conn.execute(
        "UPDATE facturas_emitidas SET monto_pagado = ?, saldo_pendiente = ?, estado = ? WHERE id = ?",
        (nuevo_pag, nuevo_sal, nuevo_est, int(factura_id)),
    )
    conn.commit()
    conn.close()
    return True, f"Pago {ref_c} aplicado. Estado de factura: {nuevo_est} (saldo pendiente: {nuevo_sal:,.2f})."


def crear_reclamacion_cliente_crm(
    empresa_cliente_id: int,
    factura_id,
    tipo: str,
    canal: str,
    responsable: str,
    descripcion: str,
    proxima_accion: str,
) -> tuple:
    desc_c = (descripcion or "").strip()
    if len(desc_c) < 5:
        return False, "Describe el detalle de la reclamación o gestión de cobro."
    cod_r = f"REC-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO reclamaciones_clientes
        (codigo, empresa_cliente_id, factura_id, fecha_reclamacion, tipo, canal,
         estado, responsable, descripcion, proxima_accion)
        VALUES (?, ?, ?, ?, ?, ?, 'ABIERTA', ?, ?, ?)
        """,
        (
            cod_r, int(empresa_cliente_id),
            int(factura_id) if factura_id is not None else None,
            date.today().isoformat(), tipo, canal,
            (responsable or "Finanzas").strip(), desc_c, (proxima_accion or "").strip(),
        ),
    )
    conn.commit()
    conn.close()
    return True, f"Reclamación {cod_r} registrada en el historial."


def actualizar_estado_reclamacion_crm(reclamacion_id: int, nuevo_estado: str, proxima_accion: str = "") -> None:
    if nuevo_estado not in ESTADOS_RECLAMACION_CRM:
        return
    f_res = date.today().isoformat() if nuevo_estado == "RESUELTA" else None
    conn = get_connection()
    conn.execute(
        """
        UPDATE reclamaciones_clientes
        SET estado = ?,
            proxima_accion = CASE WHEN TRIM(?) != '' THEN ? ELSE proxima_accion END,
            fecha_resolucion = COALESCE(?, fecha_resolucion)
        WHERE id = ?
        """,
        (nuevo_estado, proxima_accion, (proxima_accion or "").strip(), f_res, int(reclamacion_id)),
    )
    conn.commit()
    conn.close()


def previsualizar_facturacion_mensual_auto(
    anio: int,
    mes: int,
    empresas_df_in: pd.DataFrame,
    puestos_df_in: pd.DataFrame,
    contratos_df_in: pd.DataFrame,
    fichajes_df_in: pd.DataFrame,
    facturas_df_in: pd.DataFrame,
    moneda_cod_act: str,
    moneda_tasa_act: float,
) -> pd.DataFrame:
    """
    Calcula la propuesta de facturación mensual automática por cliente activo
    según sus contratos vigentes, puestos/servicios contratados y horas cerradas del mes.
    """
    import calendar as _cal_cf
    ult_dia = _cal_cf.monthrange(int(anio), int(mes))[1]
    f_ini = date(int(anio), int(mes), 1)
    f_fin = date(int(anio), int(mes), ult_dia)
    per_clave = f"{int(anio):04d}-{int(mes):02d}"
    per_lbl = f"{MESES_LARGO_ES[int(mes)]} {int(anio)}"

    fic_mes = pd.DataFrame()
    if not fichajes_df_in.empty:
        f_sub = fichajes_df_in[fichajes_df_in["estado"] == "CERRADO"].copy()
        if not f_sub.empty:
            f_sub["_d"] = pd.to_datetime(f_sub["entrada"], errors="coerce").dt.date
            fic_mes = f_sub[(f_sub["_d"] >= f_ini) & (f_sub["_d"] <= f_fin)]

    ya_fact_ids = set()
    if not facturas_df_in.empty and "periodo_clave" in facturas_df_in.columns:
        ya_fact_ids = set(
            facturas_df_in[facturas_df_in["periodo_clave"] == per_clave]["empresa_cliente_id"].astype(int).tolist()
        )

    filas = []
    for _, cli in empresas_df_in.iterrows():
        if str(cli.get("estado") or "ACTIVO").upper() != "ACTIVO":
            continue
        cid = int(cli["id"])
        cnom = str(cli["nombre"])

        # Puestos activos contratados del cliente (sin duplicar, directo de puestos_trabajo)
        p_cli = puestos_df_in[
            (puestos_df_in["empresa_id"] == cid)
            & (puestos_df_in["estado_servicio"].fillna("ACTIVO") == "ACTIVO")
        ] if not puestos_df_in.empty else pd.DataFrame()
        n_puestos = len(p_cli)

        # Contrato aceptado/activo más reciente del cliente
        ct_cli = contratos_df_in[
            (contratos_df_in["empresa_cliente_id"] == cid)
            & (contratos_df_in["estado"] == "ACEPTADO")
        ] if not contratos_df_in.empty else pd.DataFrame()
        ct_row = ct_cli.iloc[0] if not ct_cli.empty else None

        # Horas reales cerradas en el mes
        h_reales = 0.0
        if not fic_mes.empty:
            fm_c = fic_mes[fic_mes["empresa_cliente"] == cnom]
            if not fm_c.empty:
                h_reales = round(float((fm_c["horas_ordinarias"] + fm_c["horas_extra"]).sum()), 2)

        # Estimación de horas contratadas según cobertura de puestos activos
        h_contratadas_est = 0.0
        for _, pr in p_cli.iterrows():
            v_req = max(1, int(pr.get("vigilantes_requeridos") or 1))
            tc = str(pr.get("tipo_cobertura") or "24H_2X12")
            h_dia = 24.0 if tc.startswith("24H") else 12.0
            h_contratadas_est += v_req * h_dia * ult_dia

        tarifa_eur = float(ct_row["tarifa_acordada_eur"]) if ct_row is not None else float(cli["tarifa_hora_facturada"] or 18.0)
        tarifa_mon = round(tarifa_eur * moneda_tasa_act, 2)
        modalidad = str(ct_row["modalidad_cobro"]) if ct_row is not None else "HORAS_REALES"
        iva_pct = float(ct_row["iva_pct"]) if ct_row is not None else float(cli.get("iva_defecto") or (18.0 if moneda_cod_act == "DOP" else 21.0))
        dia_fac = int(ct_row["dia_facturacion"]) if ct_row is not None else int(cli.get("dia_facturacion") or 1)
        d_cred = int(ct_row["dias_credito"]) if ct_row is not None else int(cli.get("dias_credito") or 30)

        if modalidad == "MENSUAL_FIJO" and ct_row is not None and float(ct_row["monto_mensual_fijo_eur"] or 0.0) > 0:
            hrs_fac = round(float(ct_row["horas_mensuales_base"] or h_contratadas_est or 720.0), 2)
            subtotal_m = round(float(ct_row["monto_mensual_fijo_eur"]) * moneda_tasa_act, 2)
            tarifa_eff = round(subtotal_m / max(1.0, hrs_fac), 2)
            base_desc = "Tarifa mensual fija de contrato"
        elif modalidad == "HORAS_CONTRATADAS":
            hrs_fac = round(float(ct_row["horas_mensuales_base"]) if (ct_row is not None and float(ct_row["horas_mensuales_base"] or 0) > 0) else max(160.0, h_contratadas_est), 2)
            subtotal_m = round(hrs_fac * tarifa_mon, 2)
            tarifa_eff = tarifa_mon
            base_desc = "Horas mensuales contratadas"
        else:
            hrs_fac = h_reales if h_reales > 0 else (round(h_contratadas_est, 2) if h_contratadas_est > 0 else 160.0)
            subtotal_m = round(hrs_fac * tarifa_mon, 2)
            tarifa_eff = tarifa_mon
            base_desc = "Horas reales trabajadas (fichajes)" if h_reales > 0 else "Horas contratadas estimadas (sin cierres aún)"

        iva_m = round(subtotal_m * (iva_pct / 100.0), 2)
        tot_m = round(subtotal_m + iva_m, 2)
        f_em_prop = date(int(anio), int(mes), min(ult_dia, max(1, dia_fac)))
        f_ven_prop = f_em_prop + timedelta(days=d_cred)

        filas.append({
            "cliente_id": cid,
            "cliente_nombre": cnom,
            "contrato_id": int(ct_row["id"]) if ct_row is not None else None,
            "contrato_codigo": str(ct_row["codigo"]) if ct_row is not None else "Sin contrato formal",
            "puestos_activos": n_puestos,
            "modalidad": modalidad,
            "base_calculo": base_desc,
            "horas_reales_mes": h_reales,
            "horas_facturar": hrs_fac,
            "tarifa_mon": tarifa_eff,
            "subtotal_mon": subtotal_m,
            "iva_pct": iva_pct,
            "iva_mon": iva_m,
            "total_mon": tot_m,
            "fecha_emision": f_em_prop,
            "fecha_vencimiento": f_ven_prop,
            "periodo_clave": per_clave,
            "periodo_lbl": per_lbl,
            "ya_facturado": cid in ya_fact_ids,
        })
    return pd.DataFrame(filas)




CATEGORIAS_GASTO_CTB = [
    "Alquiler y Servicios",
    "Combustible y Vehículos",
    "Telecomunicaciones / 4G / GPS",
    "Uniformes y Equipos",
    "Seguros y Fianzas",
    "Mantenimiento",
    "Honorarios / Legal",
    "Impuestos y Tasas",
    "Publicidad / Comercial",
    "Comisiones Bancarias",
    "Otros",
]
CATEGORIAS_PRESUPUESTO_CTB = ["Nómina y Aportes"] + CATEGORIAS_GASTO_CTB
CATEGORIAS_ACTIVO_CTB = [
    "Vehículos",
    "Equipos de Cómputo",
    "Mobiliario",
    "Seguridad / CCTV / Radios",
    "Instalaciones",
    "Otro",
]
METODOS_PAGO_CTB = ["Transferencia Bancaria", "Efectivo", "Tarjeta Empresarial", "Cheque", "Débito Automático"]
TIPOS_MOV_BANCO_LABELS = {
    "OTRO_INGRESO": "➕ Otro ingreso / Reembolso",
    "NOMINA_PAGO": "➖ Pago de nómina",
    "IMPUESTO_PAGO": "➖ Pago de impuestos / TSS",
    "COMISION_BANCARIA": "➖ Comisión bancaria",
    "PAGO_CXP": "➖ Pago cuenta por pagar",
    "TRANSFERENCIA_IN": "🔁 Transferencia recibida",
    "TRANSFERENCIA_OUT": "🔁 Transferencia enviada",
    "AJUSTE": "⚖️ Ajuste bancario",
}


def _safe_float(val, default: float = 0.0) -> float:
    try:
        v = float(val)
        return default if pd.isna(v) else v
    except (TypeError, ValueError):
        return default


def _monto_a_eur_base(val: float, mon_origen: str, tasa_reg: float, mon_cod_portal: str, tasa_eur_portal: float, tasa_sec_a_prin_p: float, mon_sec_cod_p: str, mon_sec_act_p: bool) -> float:
    """Convierte un importe almacenado en facturas/pagos a la moneda base interna (EUR)."""
    mc = str(mon_origen or "BASE_EUR").strip().upper()
    v = _safe_float(val, 0.0)
    if mc == "BASE_EUR" or mc not in MONEDAS_DISPONIBLES:
        return round(v, 2)
    if mc == "EUR":
        return round(v, 2)
    if mc == mon_cod_portal:
        return round(v / max(0.0001, tasa_eur_portal), 2)
    if mon_sec_act_p and mc == mon_sec_cod_p:
        t_use = _safe_float(tasa_reg, 0.0)
        if t_use <= 0 or t_use == 1.0:
            t_use = tasa_sec_a_prin_p
        val_prin = v * t_use
        return round(val_prin / max(0.0001, tasa_eur_portal), 2)
    t_orig_eur = float(MONEDAS_DISPONIBLES[mc]["tasa_defecto"])
    return round(v / max(0.0001, t_orig_eur), 2)


def sincronizar_estados_cxp_vencidas() -> int:
    hoy_iso = date.today().isoformat()
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, fecha_vencimiento, monto_total_eur, monto_pagado_eur, saldo_pendiente_eur, estado FROM cuentas_por_pagar WHERE estado != 'PAGADA'"
    ).fetchall()
    n_upd = 0
    for r in rows:
        tot = float(r["monto_total_eur"] or 0.0)
        pag = float(r["monto_pagado_eur"] or 0.0)
        sal = round(max(0.0, tot - pag), 2)
        est_a = str(r["estado"] or "PENDIENTE").upper()
        fv = str(r["fecha_vencimiento"] or "")[:10]
        if sal <= 0.01:
            n_est, sal = "PAGADA", 0.0
        elif fv and fv < hoy_iso:
            n_est = "VENCIDA"
        elif pag > 0.01:
            n_est = "PARCIAL"
        else:
            n_est = "PENDIENTE"
        if n_est != est_a or abs(sal - float(r["saldo_pendiente_eur"] or 0.0)) >= 0.01:
            conn.execute("UPDATE cuentas_por_pagar SET estado = ?, saldo_pendiente_eur = ? WHERE id = ?", (n_est, sal, int(r["id"])))
            n_upd += 1
    conn.commit()
    conn.close()
    return n_upd


def cargar_cuentas_bancarias(solo_activas: bool = True) -> pd.DataFrame:
    conn = get_connection()
    ws = "WHERE activa = 1" if solo_activas else ""
    df = pd.read_sql_query(f"SELECT * FROM cuentas_bancarias {ws} ORDER BY id ASC", conn)
    conn.close()
    return df


def cargar_gastos_operativos() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query(
        """
        SELECT g.*,
               COALESCE(cb.nombre, 'Sin cuenta') AS cuenta_nombre,
               COALESCE(p.nombre, 'General (Empresa)') AS puesto_nombre,
               COALESCE(ec.nombre, 'General') AS cliente_nombre
        FROM gastos_operativos g
        LEFT JOIN cuentas_bancarias cb ON g.cuenta_bancaria_id = cb.id
        LEFT JOIN puestos_trabajo p ON g.puesto_id = p.id
        LEFT JOIN empresas_cliente ec ON g.empresa_cliente_id = ec.id
        ORDER BY g.fecha DESC, g.id DESC
        """,
        conn,
    )
    conn.close()
    return df


def cargar_cuentas_por_pagar() -> pd.DataFrame:
    sincronizar_estados_cxp_vencidas()
    conn = get_connection()
    df = pd.read_sql_query(
        """
        SELECT cx.*,
               COALESCE(p.nombre, 'General (Empresa)') AS puesto_nombre,
               COALESCE(cb.nombre, '—') AS cuenta_nombre
        FROM cuentas_por_pagar cx
        LEFT JOIN puestos_trabajo p ON cx.puesto_id = p.id
        LEFT JOIN cuentas_bancarias cb ON cx.cuenta_bancaria_id = cb.id
        ORDER BY CASE WHEN cx.estado = 'VENCIDA' THEN 0 WHEN cx.estado IN ('PENDIENTE', 'PARCIAL') THEN 1 ELSE 2 END, cx.fecha_vencimiento ASC
        """,
        conn,
    )
    conn.close()
    return df


def cargar_movimientos_bancarios() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query(
        """
        SELECT m.*, cb.nombre AS cuenta_nombre, cb.tipo AS cuenta_tipo
        FROM movimientos_bancarios m
        JOIN cuentas_bancarias cb ON m.cuenta_bancaria_id = cb.id
        ORDER BY m.fecha DESC, m.id DESC
        """,
        conn,
    )
    conn.close()
    return df


def cargar_activos_fijos() -> pd.DataFrame:
    conn = get_connection()
    df = pd.read_sql_query(
        """
        SELECT a.*, COALESCE(p.nombre, 'Oficina / Central') AS ubicacion_nombre
        FROM activos_fijos a
        LEFT JOIN puestos_trabajo p ON a.ubicacion_puesto_id = p.id
        ORDER BY a.id DESC
        """,
        conn,
    )
    conn.close()
    if not df.empty:
        hoy_d = date.today()
        dep_m_l, dep_a_l, val_l_l, pct_d_l = [], [], [], []
        for _, r in df.iterrows():
            costo = float(r.get("costo_adquisicion_eur") or 0.0)
            res = min(costo, max(0.0, float(r.get("valor_residual_eur") or 0.0)))
            vida = max(1, int(r.get("vida_util_meses") or 36))
            base_dep = max(0.0, costo - res)
            dep_mes = round(base_dep / vida, 2)
            try:
                f_adq = date.fromisoformat(str(r.get("fecha_adquisicion") or hoy_d.isoformat())[:10])
                meses_t = max(0, (hoy_d.year - f_adq.year) * 12 + (hoy_d.month - f_adq.month))
            except Exception:
                meses_t = 0
            if str(r.get("estado") or "ACTIVO") == "DE_BAJA":
                dep_acum = base_dep
                val_lib = 0.0
                dep_mes = 0.0
            else:
                dep_acum = round(min(base_dep, dep_mes * meses_t), 2)
                val_lib = round(max(res, costo - dep_acum), 2)
            pct_dep = round((dep_acum / base_dep) * 100.0, 1) if base_dep > 0 else 0.0
            dep_m_l.append(dep_mes)
            dep_a_l.append(dep_acum)
            val_l_l.append(val_lib)
            pct_d_l.append(pct_dep)
        df["dep_mensual_eur"] = dep_m_l
        df["dep_acumulada_eur"] = dep_a_l
        df["valor_libros_eur"] = val_l_l
        df["pct_depreciado"] = pct_d_l
    return df


def cargar_presupuestos_mensuales(periodo_clave: str = "") -> pd.DataFrame:
    conn = get_connection()
    if periodo_clave:
        df = pd.read_sql_query("SELECT * FROM presupuestos_mensuales WHERE periodo_clave = ? ORDER BY categoria ASC", conn, params=(periodo_clave,))
    else:
        df = pd.read_sql_query("SELECT * FROM presupuestos_mensuales ORDER BY periodo_clave DESC, categoria ASC", conn)
    conn.close()
    return df


def guardar_cuenta_bancaria(
    cuenta_id,
    nombre: str,
    tipo: str,
    entidad: str,
    numero_enmascarado: str,
    moneda_codigo: str,
    saldo_inicial_eur: float,
    saldo_banco_externo_eur: float,
) -> tuple:
    nom_c = (nombre or "").strip()
    if len(nom_c) < 2:
        return False, "El nombre de la cuenta es obligatorio."
    tipo_c = tipo if tipo in ("BANCO", "CAJA", "TARJETA") else "BANCO"
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_connection()
    if cuenta_id is None:
        if conn.execute("SELECT id FROM cuentas_bancarias WHERE lower(nombre) = lower(?)", (nom_c,)).fetchone():
            conn.close()
            return False, f"Ya existe una cuenta llamada '{nom_c}'."
        conn.execute(
            """
            INSERT INTO cuentas_bancarias
            (nombre, tipo, entidad, numero_enmascarado, moneda_codigo,
             saldo_inicial_eur, saldo_banco_externo_eur, ultima_actualizacion, activa)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)
            """,
            (nom_c, tipo_c, (entidad or "").strip(), (numero_enmascarado or "").strip(), moneda_codigo, float(saldo_inicial_eur), float(saldo_banco_externo_eur), ahora_iso),
        )
        msg = f"Cuenta '{nom_c}' creada correctamente."
    else:
        conn.execute(
            """
            UPDATE cuentas_bancarias
            SET nombre = ?, tipo = ?, entidad = ?, numero_enmascarado = ?, moneda_codigo = ?,
                saldo_inicial_eur = ?, saldo_banco_externo_eur = ?, ultima_actualizacion = ?
            WHERE id = ?
            """,
            (nom_c, tipo_c, (entidad or "").strip(), (numero_enmascarado or "").strip(), moneda_codigo, float(saldo_inicial_eur), float(saldo_banco_externo_eur), ahora_iso, int(cuenta_id)),
        )
        msg = f"Cuenta '{nom_c}' actualizada."
    conn.commit()
    conn.close()
    return True, msg


def actualizar_saldo_banco_externo(cuenta_id: int, saldo_externo_eur: float) -> None:
    conn = get_connection()
    conn.execute(
        "UPDATE cuentas_bancarias SET saldo_banco_externo_eur = ?, ultima_actualizacion = ? WHERE id = ?",
        (float(saldo_externo_eur), datetime.now().isoformat(timespec="seconds"), int(cuenta_id)),
    )
    conn.commit()
    conn.close()


def crear_gasto_operativo(
    fecha_obj: date,
    categoria: str,
    proveedor: str,
    concepto: str,
    monto_eur: float,
    metodo_pago: str,
    cuenta_bancaria_id,
    puesto_id,
    empresa_cliente_id,
    estado: str,
    referencia: str,
    revisado: bool,
    notas: str,
    actor: str,
) -> tuple:
    conc_c = (concepto or "").strip()
    m = round(float(monto_eur or 0.0), 2)
    if len(conc_c) < 2 or m <= 0:
        return False, "Concepto y monto mayor que cero son obligatorios."
    cod = f"GAS-{fecha_obj.strftime('%Y%m%d')}-{datetime.now().strftime('%H%M%S')}"
    est_c = estado if estado in ("PAGADO", "POR_PAGAR", "POR_REVISAR") else "PAGADO"
    conn = get_connection()
    # Si se asigna a un puesto pero no se eligió cliente, heredarlo automáticamente del puesto
    cli_v = int(empresa_cliente_id) if empresa_cliente_id is not None else None
    pue_v = int(puesto_id) if puesto_id is not None else None
    if pue_v is not None and cli_v is None:
        pr = conn.execute("SELECT empresa_id FROM puestos_trabajo WHERE id = ?", (pue_v,)).fetchone()
        if pr:
            cli_v = int(pr["empresa_id"])

    conn.execute(
        """
        INSERT INTO gastos_operativos
        (codigo, fecha, categoria, proveedor, concepto, monto_eur, metodo_pago,
         cuenta_bancaria_id, puesto_id, empresa_cliente_id, estado, referencia,
         conciliado, revisado, registrado_por, fecha_registro, notas)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?)
        """,
        (
            cod, fecha_obj.isoformat(), categoria, (proveedor or "").strip(), conc_c, m,
            metodo_pago, int(cuenta_bancaria_id) if cuenta_bancaria_id is not None else None,
            pue_v, cli_v, est_c, (referencia or "").strip(),
            1 if (revisado and est_c != "POR_REVISAR") else 0,
            actor, datetime.now().isoformat(timespec="seconds"), (notas or "").strip(),
        ),
    )
    # Si el gasto queda POR_PAGAR, crear automáticamente su cuenta por pagar espejo
    if est_c == "POR_PAGAR":
        cod_cxp = f"CXP-G-{fecha_obj.strftime('%Y%m%d')}-{datetime.now().strftime('%H%M%S')}"
        conn.execute(
            """
            INSERT INTO cuentas_por_pagar
            (codigo, proveedor, categoria, concepto, fecha_emision, fecha_vencimiento,
             monto_total_eur, monto_pagado_eur, saldo_pendiente_eur, estado,
             puesto_id, cuenta_bancaria_id, referencia, notas, registrado_por, fecha_registro)
            VALUES (?, ?, ?, ?, ?, ?, ?, 0.0, ?, 'PENDIENTE', ?, NULL, ?, ?, ?, ?)
            """,
            (
                cod_cxp, (proveedor or "Proveedor General").strip(), categoria, conc_c,
                fecha_obj.isoformat(), (fecha_obj + timedelta(days=30)).isoformat(),
                m, m, pue_v, (referencia or cod).strip(), (notas or "").strip(),
                actor, datetime.now().isoformat(timespec="seconds"),
            ),
        )
    conn.commit()
    conn.close()
    return True, f"Gasto {cod} registrado correctamente."


def eliminar_gasto_operativo(gasto_id: int) -> None:
    conn = get_connection()
    conn.execute("DELETE FROM gastos_operativos WHERE id = ?", (int(gasto_id),))
    conn.commit()
    conn.close()


def crear_cuenta_por_pagar(
    proveedor: str,
    categoria: str,
    concepto: str,
    fecha_emision: date,
    fecha_vencimiento: date,
    monto_total_eur: float,
    puesto_id,
    referencia: str,
    notas: str,
    actor: str,
) -> tuple:
    prov_c = (proveedor or "").strip()
    conc_c = (concepto or "").strip()
    m = round(float(monto_total_eur or 0.0), 2)
    if not prov_c or not conc_c or m <= 0:
        return False, "Proveedor, concepto y monto mayor que cero son obligatorios."
    cod = f"CXP-{fecha_emision.strftime('%Y%m')}-{datetime.now().strftime('%H%M%S')}"
    est = "VENCIDA" if fecha_vencimiento < date.today() else "PENDIENTE"
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO cuentas_por_pagar
        (codigo, proveedor, categoria, concepto, fecha_emision, fecha_vencimiento,
         monto_total_eur, monto_pagado_eur, saldo_pendiente_eur, estado,
         puesto_id, cuenta_bancaria_id, referencia, notas, registrado_por, fecha_registro)
        VALUES (?, ?, ?, ?, ?, ?, ?, 0.0, ?, ?, ?, NULL, ?, ?, ?, ?)
        """,
        (
            cod, prov_c, categoria, conc_c, fecha_emision.isoformat(), fecha_vencimiento.isoformat(),
            m, m, est, int(puesto_id) if puesto_id is not None else None,
            (referencia or "").strip(), (notas or "").strip(), actor, datetime.now().isoformat(timespec="seconds"),
        ),
    )
    conn.commit()
    conn.close()
    return True, f"Obligación {cod} registrada en Cuentas por Pagar."


def registrar_pago_cxp(
    cxp_id: int,
    cuenta_bancaria_id: int,
    fecha_pago: date,
    monto_eur: float,
    referencia: str,
    notas: str,
    actor: str,
) -> tuple:
    m = round(float(monto_eur or 0.0), 2)
    if m <= 0:
        return False, "El importe a pagar debe ser mayor que cero."
    conn = get_connection()
    r = conn.execute("SELECT * FROM cuentas_por_pagar WHERE id = ?", (int(cxp_id),)).fetchone()
    if not r:
        conn.close()
        return False, "La cuenta por pagar no existe."
    sal_prev = float(r["saldo_pendiente_eur"] or 0.0)
    if sal_prev <= 0.01:
        conn.close()
        return False, "Esta obligación ya está pagada."
    abono = min(sal_prev, m)
    n_pag = round(float(r["monto_pagado_eur"] or 0.0) + abono, 2)
    n_sal = round(max(0.0, float(r["monto_total_eur"]) - n_pag), 2)
    fv = str(r["fecha_vencimiento"] or "")[:10]
    n_est = "PAGADA" if n_sal <= 0.01 else ("VENCIDA" if (fv and fv < date.today().isoformat()) else "PARCIAL")
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    ref_c = (referencia or "").strip() or f"PG-CXP-{datetime.now().strftime('%H%M%S')}"
    conn.execute(
        "UPDATE cuentas_por_pagar SET monto_pagado_eur = ?, saldo_pendiente_eur = ?, estado = ?, cuenta_bancaria_id = ? WHERE id = ?",
        (n_pag, 0.0 if n_est == "PAGADA" else n_sal, n_est, int(cuenta_bancaria_id), int(cxp_id)),
    )
    conn.execute(
        """
        INSERT INTO movimientos_bancarios
        (cuenta_bancaria_id, fecha, tipo, concepto, referencia, monto_eur, cxp_id, conciliado, revisado, registrado_por, fecha_registro)
        VALUES (?, ?, 'PAGO_CXP', ?, ?, ?, ?, 0, 1, ?, ?)
        """,
        (int(cuenta_bancaria_id), fecha_pago.isoformat(), f"Pago CxP {r['codigo']} — {r['proveedor']} ({r['categoria']})", ref_c, abono, int(cxp_id), actor, ahora_iso),
    )
    conn.commit()
    conn.close()
    return True, f"Pago aplicado a {r['codigo']}. Estado: {n_est}."


def crear_movimiento_bancario(
    cuenta_bancaria_id: int,
    fecha_obj: date,
    tipo: str,
    concepto: str,
    referencia: str,
    monto_eur: float,
    revisado: bool,
    actor: str,
) -> tuple:
    conc_c = (concepto or "").strip()
    m = round(float(monto_eur or 0.0), 2)
    if not conc_c or m <= 0:
        return False, "Concepto y monto mayor que cero son obligatorios."
    if tipo not in TIPOS_MOV_BANCO_LABELS:
        return False, "Tipo de movimiento no válido."
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO movimientos_bancarios
        (cuenta_bancaria_id, fecha, tipo, concepto, referencia, monto_eur, cxp_id, conciliado, revisado, registrado_por, fecha_registro)
        VALUES (?, ?, ?, ?, ?, ?, NULL, 0, ?, ?, ?)
        """,
        (int(cuenta_bancaria_id), fecha_obj.isoformat(), tipo, conc_c, (referencia or "").strip(), m, 1 if revisado else 0, actor, datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    conn.close()
    return True, "Movimiento bancario registrado correctamente."


def registrar_transferencia_bancaria(
    origen_id: int,
    destino_id: int,
    fecha_obj: date,
    monto_eur: float,
    referencia: str,
    concepto: str,
    actor: str,
) -> tuple:
    if int(origen_id) == int(destino_id):
        return False, "La cuenta origen y destino deben ser distintas."
    m = round(float(monto_eur or 0.0), 2)
    if m <= 0:
        return False, "El monto a transferir debe ser mayor que cero."
    ref_c = (referencia or "").strip() or f"TRF-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    conc_c = (concepto or "Transferencia interna entre cuentas").strip()
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO movimientos_bancarios
        (cuenta_bancaria_id, fecha, tipo, concepto, referencia, monto_eur, cxp_id, conciliado, revisado, registrado_por, fecha_registro)
        VALUES (?, ?, 'TRANSFERENCIA_OUT', ?, ?, ?, NULL, 1, 1, ?, ?)
        """,
        (int(origen_id), fecha_obj.isoformat(), f"{conc_c} (salida)", ref_c, m, actor, ahora_iso),
    )
    conn.execute(
        """
        INSERT INTO movimientos_bancarios
        (cuenta_bancaria_id, fecha, tipo, concepto, referencia, monto_eur, cxp_id, conciliado, revisado, registrado_por, fecha_registro)
        VALUES (?, ?, 'TRANSFERENCIA_IN', ?, ?, ?, NULL, 1, 1, ?, ?)
        """,
        (int(destino_id), fecha_obj.isoformat(), f"{conc_c} (entrada)", ref_c, m, actor, ahora_iso),
    )
    conn.commit()
    conn.close()
    return True, f"Transferencia interna {ref_c} registrada."


def marcar_conciliacion_mov(fuente: str, reg_id: int, conciliado: bool, revisado: bool = True) -> None:
    tabla = {"PAGO_CLIENTE": "pagos_clientes", "GASTO": "gastos_operativos", "MOV_BANCO": "movimientos_bancarios"}.get(fuente)
    if not tabla:
        return
    conn = get_connection()
    conn.execute(
        f"UPDATE {tabla} SET conciliado = ?, revisado = ? WHERE id = ?",
        (1 if conciliado else 0, 1 if revisado else 0, int(reg_id)),
    )
    conn.commit()
    conn.close()


def guardar_activo_fijo(
    codigo: str,
    nombre: str,
    categoria: str,
    fecha_adquisicion: date,
    costo_eur: float,
    valor_residual_eur: float,
    vida_util_meses: int,
    ubicacion_puesto_id,
    notas: str,
    actor: str,
    herramienta_ref_id=None,
) -> tuple:
    cod_c = (codigo or "").strip().upper()
    nom_c = (nombre or "").strip()
    costo = round(max(0.0, float(costo_eur or 0.0)), 2)
    if not cod_c or not nom_c or costo <= 0:
        return False, "Código, nombre y costo de adquisición mayor que cero son obligatorios."
    res = round(min(costo, max(0.0, float(valor_residual_eur or 0.0))), 2)
    vida = max(1, min(600, int(vida_util_meses or 36)))
    conn = get_connection()
    if conn.execute("SELECT id FROM activos_fijos WHERE upper(codigo) = upper(?)", (cod_c,)).fetchone():
        conn.close()
        return False, f"Ya existe un activo fijo con el código '{cod_c}'."
    conn.execute(
        """
        INSERT INTO activos_fijos
        (codigo, nombre, categoria, fecha_adquisicion, costo_adquisicion_eur,
         valor_residual_eur, vida_util_meses, ubicacion_puesto_id, estado, herramienta_ref_id, notas, registrado_por)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVO', ?, ?, ?)
        """,
        (
            cod_c, nom_c, categoria, fecha_adquisicion.isoformat(), costo, res, vida,
            int(ubicacion_puesto_id) if ubicacion_puesto_id is not None else None,
            int(herramienta_ref_id) if herramienta_ref_id is not None else None,
            (notas or "").strip(), actor,
        ),
    )
    conn.commit()
    conn.close()
    return True, f"Activo fijo '{nom_c}' ({cod_c}) registrado."


def cambiar_estado_activo_fijo(activo_id: int, nuevo_estado: str) -> None:
    if nuevo_estado not in ("ACTIVO", "EN_MANTENIMIENTO", "DE_BAJA"):
        return
    conn = get_connection()
    conn.execute("UPDATE activos_fijos SET estado = ? WHERE id = ?", (nuevo_estado, int(activo_id)))
    conn.commit()
    conn.close()


def guardar_presupuesto_categoria(periodo_clave: str, categoria: str, monto_eur: float) -> None:
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO presupuestos_mensuales (periodo_clave, categoria, monto_presupuestado_eur)
        VALUES (?, ?, ?)
        ON CONFLICT(periodo_clave, categoria) DO UPDATE SET monto_presupuestado_eur = excluded.monto_presupuestado_eur
        """,
        (str(periodo_clave), str(categoria), round(max(0.0, float(monto_eur or 0.0)), 2)),
    )
    conn.commit()
    conn.close()


def calcular_saldos_cuentas_y_unificado(
    ctas_df: pd.DataFrame,
    pag_cli_df: pd.DataFrame,
    gastos_df: pd.DataFrame,
    movs_df: pd.DataFrame,
    mon_cod_p: str,
    tasa_eur_p: float,
    tasa_sec_a_prin_p: float,
    mon_sec_cod_p: str,
    mon_sec_act_p: bool,
) -> tuple:
    """Calcula el saldo en libros exacto por cuenta bancaria/caja y unifica todos los movimientos."""
    if ctas_df.empty:
        return pd.DataFrame(), pd.DataFrame()

    id_def_cta = int(ctas_df.iloc[0]["id"])
    cta_nom_map = dict(zip(ctas_df["id"].astype(int), ctas_df["nombre"]))
    filas_mov = []

    if not pag_cli_df.empty:
        for _, r in pag_cli_df.iterrows():
            cid = int(r["cuenta_bancaria_id"]) if pd.notna(r.get("cuenta_bancaria_id")) else id_def_cta
            m_eur = _monto_a_eur_base(r["monto_recibido"], r.get("moneda_codigo"), r.get("tasa_aplicada", 1.0), mon_cod_p, tasa_eur_p, tasa_sec_a_prin_p, mon_sec_cod_p, mon_sec_act_p)
            filas_mov.append({
                "fuente": "PAGO_CLIENTE",
                "reg_id": int(r["id"]),
                "cuenta_id": cid,
                "cuenta_nombre": cta_nom_map.get(cid, "Cuenta Principal"),
                "fecha": str(r["fecha_pago"])[:10],
                "tipo": "COBRO_CLIENTE",
                "concepto": f"Cobro factura {r.get('numero_factura', '')} — {r.get('empresa_cliente', '')}",
                "referencia": str(r.get("referencia") or ""),
                "monto_signed_eur": abs(m_eur),
                "conciliado": int(r.get("conciliado") or 0) if pd.notna(r.get("conciliado")) else 0,
                "revisado": int(r.get("revisado") or 0) if pd.notna(r.get("revisado")) else 0,
            })

    if not gastos_df.empty:
        for _, r in gastos_df.iterrows():
            if str(r.get("estado") or "").upper() == "POR_PAGAR":
                continue
            cid = int(r["cuenta_bancaria_id"]) if pd.notna(r.get("cuenta_bancaria_id")) else id_def_cta
            filas_mov.append({
                "fuente": "GASTO",
                "reg_id": int(r["id"]),
                "cuenta_id": cid,
                "cuenta_nombre": cta_nom_map.get(cid, "Cuenta Principal"),
                "fecha": str(r["fecha"])[:10],
                "tipo": f"GASTO · {r['categoria']}",
                "concepto": f"{r['concepto']} ({r.get('proveedor') or 'Sin prov.'})",
                "referencia": str(r.get("referencia") or r.get("codigo") or ""),
                "monto_signed_eur": -abs(float(r["monto_eur"] or 0.0)),
                "conciliado": int(r.get("conciliado") or 0),
                "revisado": int(r.get("revisado") or 0),
            })

    if not movs_df.empty:
        tipos_in = {"OTRO_INGRESO", "TRANSFERENCIA_IN"}
        for _, r in movs_df.iterrows():
            cid = int(r["cuenta_bancaria_id"])
            t_m = str(r["tipo"])
            m_abs = abs(float(r["monto_eur"] or 0.0))
            m_sig = m_abs if t_m in tipos_in else (float(r["monto_eur"]) if t_m == "AJUSTE" else -m_abs)
            filas_mov.append({
                "fuente": "MOV_BANCO",
                "reg_id": int(r["id"]),
                "cuenta_id": cid,
                "cuenta_nombre": cta_nom_map.get(cid, "Cuenta Principal"),
                "fecha": str(r["fecha"])[:10],
                "tipo": t_m,
                "concepto": str(r["concepto"]),
                "referencia": str(r.get("referencia") or ""),
                "monto_signed_eur": round(m_sig, 2),
                "conciliado": int(r.get("conciliado") or 0),
                "revisado": int(r.get("revisado") or 0),
            })

    mov_uni_df = pd.DataFrame(filas_mov)
    if not mov_uni_df.empty:
        mov_uni_df = mov_uni_df.sort_values(["fecha", "reg_id"], ascending=[False, False]).reset_index(drop=True)

    resumen_ctas = []
    for _, cr in ctas_df.iterrows():
        cid = int(cr["id"])
        s_ini = float(cr["saldo_inicial_eur"] or 0.0)
        s_ext = float(cr["saldo_banco_externo_eur"] or 0.0)
        if not mov_uni_df.empty:
            sub = mov_uni_df[mov_uni_df["cuenta_id"] == cid]
            delta = float(sub["monto_signed_eur"].sum()) if not sub.empty else 0.0
            n_pend_conc = int((sub["conciliado"] == 0).sum()) if not sub.empty else 0
            n_pend_rev = int((sub["revisado"] == 0).sum()) if not sub.empty else 0
        else:
            delta, n_pend_conc, n_pend_rev = 0.0, 0, 0
        s_lib = round(s_ini + delta, 2)
        resumen_ctas.append({
            **cr.to_dict(),
            "saldo_libros_eur": s_lib,
            "diferencia_eur": round(s_ext - s_lib, 2),
            "por_conciliar": n_pend_conc,
            "por_revisar": n_pend_rev,
        })

    return pd.DataFrame(resumen_ctas), mov_uni_df


def calcular_flujo_efectivo_mensual(
    mov_uni_df: pd.DataFrame,
    nominas_df: pd.DataFrame,
    fichajes_df_in: pd.DataFrame,
    pct_patronal: float,
    meses_atras: int = 4,
) -> pd.DataFrame:
    """Devuelve entradas y salidas reales por mes (excluyendo transferencias internas)."""
    hoy = date.today()
    meses = []
    for k in range(meses_atras - 1, -1, -1):
        y, m = hoy.year, hoy.month - k
        while m <= 0:
            m += 12
            y -= 1
        meses.append((y, m, f"{y:04d}-{m:02d}", f"{MESES_ES[m].upper()}"))

    filas = []
    for y, m, p_key, p_lbl in meses:
        entradas = 0.0
        salidas = 0.0
        hay_nom_pago_mov = False
        if not mov_uni_df.empty:
            sub = mov_uni_df[
                mov_uni_df["fecha"].astype(str).str.startswith(p_key)
                & (~mov_uni_df["tipo"].isin(["TRANSFERENCIA_IN", "TRANSFERENCIA_OUT"]))
            ]
            if not sub.empty:
                entradas = float(sub[sub["monto_signed_eur"] > 0]["monto_signed_eur"].sum())
                salidas = abs(float(sub[sub["monto_signed_eur"] < 0]["monto_signed_eur"].sum()))
                hay_nom_pago_mov = bool((sub["tipo"] == "NOMINA_PAGO").any())

        # Si aún no se registró un asiento manual NOMINA_PAGO este mes, reflejar nómina cerrada (o proyección mes actual)
        if not hay_nom_pago_mov:
            nom_mes = nominas_df[nominas_df["periodo_clave"] == p_key] if (not nominas_df.empty and "periodo_clave" in nominas_df.columns) else pd.DataFrame()
            if not nom_mes.empty:
                salidas += float(nom_mes["total_coste_empresa"].sum())
            elif p_key == hoy.strftime("%Y-%m") and not fichajes_df_in.empty:
                fm = fichajes_df_in[(fichajes_df_in["estado"] == "CERRADO") & (fichajes_df_in["entrada"].astype(str).str.startswith(p_key))]
                if not fm.empty:
                    salidas += float(fm["coste_laboral"].sum()) * (1.0 + pct_patronal / 100.0)

        filas.append({
            "periodo_clave": p_key,
            "mes_lbl": p_lbl,
            "entradas_eur": round(entradas, 2),
            "salidas_eur": round(salidas, 2),
            "flujo_neto_eur": round(entradas - salidas, 2),
        })
    return pd.DataFrame(filas)


def calcular_costos_puestos_y_clientes(
    puestos_df_in: pd.DataFrame,
    cli_df_in: pd.DataFrame,
    fichajes_df_in: pd.DataFrame,
    gastos_df_in: pd.DataFrame,
    fac_df_in: pd.DataFrame,
    pct_patronal: float,
    mon_cod_p: str,
    tasa_eur_p: float,
    tasa_sec_a_prin_p: float,
    mon_sec_cod_p: str,
    mon_sec_act_p: bool,
    prorratear_gastos_fijos: bool = False,
    periodo_clave: str = "",
) -> tuple:
    """
    Fuente única de verdad: calcula el costo real de mantener cada puesto de seguridad
    y la rentabilidad consolidada por empresa cliente (usado tanto en Contabilidad como en Clientes).
    """
    pat_f = max(0.0, float(pct_patronal or 0.0)) / 100.0
    cerr = fichajes_df_in[fichajes_df_in["estado"] == "CERRADO"].copy() if not fichajes_df_in.empty else pd.DataFrame()
    gast = gastos_df_in.copy() if not gastos_df_in.empty else pd.DataFrame()
    facs = fac_df_in[fac_df_in["estado"] != "BORRADOR"].copy() if not fac_df_in.empty else pd.DataFrame()

    if periodo_clave:
        if not cerr.empty:
            cerr = cerr[cerr["entrada"].astype(str).str.startswith(periodo_clave)]
        if not gast.empty:
            gast = gast[gast["fecha"].astype(str).str.startswith(periodo_clave)]
        if not facs.empty:
            facs = facs[facs["fecha_emision"].astype(str).str.startswith(periodo_clave)]

    gastos_generales_eur = float(gast[gast["puesto_id"].isna()]["monto_eur"].sum()) if not gast.empty else 0.0
    puestos_act = puestos_df_in[puestos_df_in["estado_servicio"].fillna("ACTIVO") == "ACTIVO"] if not puestos_df_in.empty else puestos_df_in
    n_p_act = max(1, len(puestos_act))
    overhead_por_puesto = round(gastos_generales_eur / n_p_act, 2) if (prorratear_gastos_fijos and len(puestos_df_in) > 0) else 0.0

    filas_p = []
    for _, pr in puestos_df_in.iterrows():
        pid = int(pr["id"])
        cid = int(pr["empresa_id"])
        fc_p = cerr[cerr["puesto_id"] == pid] if not cerr.empty else pd.DataFrame()
        h_ord = float(fc_p["horas_ordinarias"].sum()) if not fc_p.empty else 0.0
        h_ext = float(fc_p["horas_extra"].sum()) if not fc_p.empty else 0.0
        h_noc = float(fc_p["horas_nocturnas"].sum()) if not fc_p.empty else 0.0
        sal_vig = float(fc_p["coste_laboral"].sum()) if not fc_p.empty else 0.0
        ap_pat = round(sal_vig * pat_f, 2)
        ing_p = float(fc_p["ingreso_facturado"].sum()) if not fc_p.empty else 0.0

        gp = gast[gast["puesto_id"] == pid] if not gast.empty else pd.DataFrame()
        g_dir = float(gp["monto_eur"].sum()) if not gp.empty else 0.0
        g_fijo_asig = overhead_por_puesto if str(pr.get("estado_servicio") or "ACTIVO") == "ACTIVO" else 0.0
        costo_tot = round(sal_vig + ap_pat + g_dir + g_fijo_asig, 2)
        ben = round(ing_p - costo_tot, 2)
        mar_pct = round((ben / ing_p) * 100.0, 1) if ing_p > 0 else 0.0

        filas_p.append({
            "puesto_id": pid,
            "cliente_id": cid,
            "Puesto": str(pr["nombre"]),
            "Localidad": str(pr["localidad"]),
            "Cliente": str(pr["empresa_nombre"]),
            "Horas Ord.": round(h_ord, 1),
            "Horas Extra": round(h_ext, 1),
            "Horas Noct.": round(h_noc, 1),
            "Salarios_eur": round(sal_vig, 2),
            "Aporte_Pat_eur": ap_pat,
            "Gastos_Directos_eur": round(g_dir, 2),
            "Prorrateo_Fijo_eur": round(g_fijo_asig, 2),
            "Costo_Total_eur": costo_tot,
            "Ingreso_eur": round(ing_p, 2),
            "Beneficio_eur": ben,
            "Margen_pct": mar_pct,
            "En_Perdida": bool(ing_p > 0 and ben < 0) or bool(ing_p == 0 and costo_tot > 0),
        })
    df_puestos_c = pd.DataFrame(filas_p)

    filas_c = []
    for _, cl in cli_df_in.iterrows():
        cid = int(cl["id"])
        cnom = str(cl["nombre"])
        sub_p = df_puestos_c[df_puestos_c["cliente_id"] == cid] if not df_puestos_c.empty else pd.DataFrame()
        n_srv = len(sub_p)
        h_trab = float((sub_p["Horas Ord."] + sub_p["Horas Extra"]).sum()) if not sub_p.empty else 0.0
        costo_pers = float((sub_p["Salarios_eur"] + sub_p["Aporte_Pat_eur"]).sum()) if not sub_p.empty else 0.0
        g_puesto = float(sub_p["Gastos_Directos_eur"].sum()) if not sub_p.empty else 0.0
        g_cli_sin_puesto = float(gast[(gast["empresa_cliente_id"] == cid) & (gast["puesto_id"].isna())]["monto_eur"].sum()) if not gast.empty else 0.0
        g_prorr = float(sub_p["Prorrateo_Fijo_eur"].sum()) if (not sub_p.empty and prorratear_gastos_fijos) else 0.0
        costo_cli_tot = round(costo_pers + g_puesto + (0.0 if prorratear_gastos_fijos else g_cli_sin_puesto) + g_prorr, 2)
        ing_ops = float(sub_p["Ingreso_eur"].sum()) if not sub_p.empty else 0.0

        f_c = facs[facs["empresa_cliente_id"] == cid] if not facs.empty else pd.DataFrame()
        sub_fac_eur = sum(_monto_a_eur_base(r["subtotal"], r["moneda_codigo"], r.get("tasa_aplicada", 1.0), mon_cod_p, tasa_eur_p, tasa_sec_a_prin_p, mon_sec_cod_p, mon_sec_act_p) for _, r in f_c.iterrows()) if not f_c.empty else 0.0
        tot_fac_eur = sum(_monto_a_eur_base(r["total_factura"], r["moneda_codigo"], r.get("tasa_aplicada", 1.0), mon_cod_p, tasa_eur_p, tasa_sec_a_prin_p, mon_sec_cod_p, mon_sec_act_p) for _, r in f_c.iterrows()) if not f_c.empty else 0.0
        cob_eur = sum(_monto_a_eur_base(r.get("monto_pagado", 0.0), r["moneda_codigo"], r.get("tasa_aplicada", 1.0), mon_cod_p, tasa_eur_p, tasa_sec_a_prin_p, mon_sec_cod_p, mon_sec_act_p) for _, r in f_c.iterrows()) if not f_c.empty else 0.0
        sal_eur = sum(_monto_a_eur_base(r.get("saldo_pendiente", 0.0), r["moneda_codigo"], r.get("tasa_aplicada", 1.0), mon_cod_p, tasa_eur_p, tasa_sec_a_prin_p, mon_sec_cod_p, mon_sec_act_p) for _, r in f_c.iterrows()) if not f_c.empty else 0.0

        ing_ref_eur = round(sub_fac_eur if sub_fac_eur > 0 else ing_ops, 2)
        ben_eur = round(ing_ref_eur - costo_cli_tot, 2)
        mar_pct = round((ben_eur / ing_ref_eur) * 100.0, 1) if ing_ref_eur > 0 else 0.0
        cob_pct = round((cob_eur / tot_fac_eur) * 100.0, 1) if tot_fac_eur > 0 else 0.0

        filas_c.append({
            "cliente_id": cid,
            "Cliente": cnom,
            "Servicios": n_srv,
            "Horas": round(h_trab, 1),
            "Ingresos_Base_eur": ing_ref_eur,
            "Facturado_Total_eur": round(tot_fac_eur, 2),
            "Cobrado_eur": round(cob_eur, 2),
            "Por_Cobrar_eur": round(sal_eur, 2),
            "Costo_Personal_eur": round(costo_pers, 2),
            "Gastos_Directos_eur": round(g_puesto + g_cli_sin_puesto, 2),
            "Costo_Total_eur": costo_cli_tot,
            "Beneficio_Neto_eur": ben_eur,
            "Margen_pct": mar_pct,
            "Eficiencia_Cobro_pct": cob_pct,
        })

    return df_puestos_c, pd.DataFrame(filas_c)




MEDIDAS_DISCIPLINARIAS = [
    "Pendiente de definir",
    "Llamado de atención verbal",
    "Amonestación escrita",
    "Capacitación / Reinducción",
    "Reubicación de puesto",
    "Descuento / Reposición de equipo",
    "Suspensión temporal",
    "Propuesta de desvinculación",
    "Otra medida",
]
ESTADOS_DISCIPLINA = [
    "ABIERTA",
    "EN_REVISION",
    "MEDIDA_APLICADA",
    "EN_SEGUIMIENTO",
    "CERRADA",
]
ETIQUETAS_ESTADO_DISC = {
    "ABIERTA": "🔴 Abierta",
    "EN_REVISION": "🟠 En Revisión",
    "MEDIDA_APLICADA": "🔵 Medida Aplicada",
    "EN_SEGUIMIENTO": "🟡 En Seguimiento",
    "CERRADA": "✅ Cerrada",
}


def guardar_evidencia_disciplina(file_bytes: bytes, nombre_original: str, empleado_id: int) -> str:
    carpeta = os.path.join("data", "evidencias_disciplina")
    os.makedirs(carpeta, exist_ok=True)
    _, ext = os.path.splitext(nombre_original or "")
    ext_c = ext.lower() if ext.lower() in (".jpg", ".jpeg", ".png", ".pdf") else ".pdf"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta = os.path.join(carpeta, f"disc_emp{int(empleado_id)}_{ts}{ext_c}")
    with open(ruta, "wb") as f:
        f.write(file_bytes)
    return ruta


def cargar_seguimiento_falta(falta_id: int) -> pd.DataFrame:
    conn = get_connection()
    df_s = pd.read_sql_query(
        "SELECT * FROM faltas_seguimiento_log WHERE falta_id = ? ORDER BY id DESC",
        conn,
        params=(int(falta_id),),
    )
    conn.close()
    return df_s


def cargar_todas_faltas_disciplinarias() -> pd.DataFrame:
    """Incluye empleados activos e históricos/desvinculados para no perder historial."""
    conn = get_connection()
    df_f = pd.read_sql_query(
        """
        SELECT fd.*,
               emp.codigo AS cod_empleado,
               emp.nombre AS empleado,
               emp.telefono AS telefono_empleado,
               emp.telegram_chat_id AS telegram_empleado,
               emp.activo AS empleado_activo,
               COALESCE(p.nombre, 'General') AS puesto,
               COALESCE(p.localidad, 'General') AS localidad,
               COALESCE(ec.nombre, 'General') AS empresa_cliente
        FROM faltas_disciplinarias fd
        JOIN empleados emp ON fd.empleado_id = emp.id
        LEFT JOIN puestos_trabajo p ON fd.puesto_id = p.id
        LEFT JOIN empresas_cliente ec ON p.empresa_id = ec.id
        ORDER BY fd.fecha DESC, fd.id DESC
        """,
        conn,
    )
    conn.close()
    return df_f


def registrar_incidencia_disciplinaria(
    empleado_id: int,
    puesto_id,
    fecha_hecho_dt: datetime,
    tipo: str,
    gravedad: str,
    descripcion: str,
    supervisor_usuario_id,
    supervisor_reporta: str,
    medida_adoptada: str,
    detalle_medida: str,
    estado_seguimiento: str,
    evidencia_bytes=None,
    evidencia_nombre: str = "",
) -> tuple:
    desc_c = (descripcion or "").strip() or "Sin observaciones adicionales."
    sup_c = (supervisor_reporta or "").strip() or "Supervisión"
    med_c = medida_adoptada if medida_adoptada in MEDIDAS_DISCIPLINARIAS else "Pendiente de definir"
    est_c = estado_seguimiento if estado_seguimiento in ESTADOS_DISCIPLINA else "ABIERTA"
    fecha_hecho_iso = fecha_hecho_dt.isoformat(timespec="seconds")
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    f_cierre = ahora_iso if est_c == "CERRADA" else None

    ruta_ev = None
    nom_ev = ""
    if evidencia_bytes:
        ruta_ev = guardar_evidencia_disciplina(evidencia_bytes, evidencia_nombre, empleado_id)
        nom_ev = (evidencia_nombre or os.path.basename(ruta_ev)).strip()

    cod_inc = f"INC-LAB-{fecha_hecho_dt.strftime('%Y%m%d')}-{datetime.now().strftime('%H%M%S')}"
    conn = get_connection()
    cur = conn.execute(
        """
        INSERT INTO faltas_disciplinarias
        (codigo, empleado_id, puesto_id, fecha, fecha_registro, tipo, gravedad, descripcion,
         notificado, supervisor_usuario_id, supervisor_reporta, medida_adoptada, detalle_medida,
         estado_seguimiento, evidencia_ruta, evidencia_nombre, fecha_cierre, actualizado_por, fecha_actualizacion)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            cod_inc,
            int(empleado_id),
            int(puesto_id) if puesto_id is not None else None,
            fecha_hecho_iso,
            ahora_iso,
            tipo,
            gravedad,
            desc_c,
            int(supervisor_usuario_id) if supervisor_usuario_id is not None else None,
            sup_c,
            med_c,
            (detalle_medida or "").strip(),
            est_c,
            ruta_ev,
            nom_ev,
            f_cierre,
            sup_c,
            ahora_iso,
        ),
    )
    falta_id = int(cur.lastrowid)
    conn.execute(
        """
        INSERT INTO faltas_seguimiento_log
        (falta_id, fecha, autor, estado_nuevo, medida_adoptada, comentario)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            falta_id,
            ahora_iso,
            sup_c,
            est_c,
            med_c,
            f"Incidencia registrada ({tipo} · {gravedad})." + (f" Medida: {detalle_medida.strip()}" if (detalle_medida or "").strip() else ""),
        ),
    )
    conn.commit()
    conn.close()
    return falta_id, cod_inc


def actualizar_seguimiento_disciplinario(
    falta_id: int,
    nuevo_estado: str,
    nueva_medida: str,
    detalle_medida: str,
    comentario_seguimiento: str,
    actor_nombre: str,
    evidencia_bytes=None,
    evidencia_nombre: str = "",
) -> tuple:
    if nuevo_estado not in ESTADOS_DISCIPLINA:
        return False, "Estado de seguimiento no válido."
    ahora_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_connection()
    row = conn.execute("SELECT empleado_id, evidencia_ruta, evidencia_nombre, fecha_cierre FROM faltas_disciplinarias WHERE id = ?", (int(falta_id),)).fetchone()
    if not row:
        conn.close()
        return False, "La incidencia seleccionada no existe."

    ruta_ev = row["evidencia_ruta"]
    nom_ev = row["evidencia_nombre"] or ""
    if evidencia_bytes:
        ruta_ev = guardar_evidencia_disciplina(evidencia_bytes, evidencia_nombre, int(row["empleado_id"]))
        nom_ev = (evidencia_nombre or os.path.basename(ruta_ev)).strip()

    f_cierre = (row["fecha_cierre"] or ahora_iso) if nuevo_estado == "CERRADA" else None
    conn.execute(
        """
        UPDATE faltas_disciplinarias
        SET estado_seguimiento = ?,
            medida_adoptada = ?,
            detalle_medida = ?,
            evidencia_ruta = ?,
            evidencia_nombre = ?,
            fecha_cierre = ?,
            actualizado_por = ?,
            fecha_actualizacion = ?
        WHERE id = ?
        """,
        (
            nuevo_estado,
            nueva_medida,
            (detalle_medida or "").strip(),
            ruta_ev,
            nom_ev,
            f_cierre,
            actor_nombre,
            ahora_iso,
            int(falta_id),
        ),
    )
    nota_log = (comentario_seguimiento or "").strip() or f"Actualización a estado {nuevo_estado} · Medida: {nueva_medida}."
    conn.execute(
        """
        INSERT INTO faltas_seguimiento_log
        (falta_id, fecha, autor, estado_nuevo, medida_adoptada, comentario)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (int(falta_id), ahora_iso, actor_nombre, nuevo_estado, nueva_medida, nota_log),
    )
    conn.commit()
    conn.close()
    return True, f"Seguimiento actualizado ({ETIQUETAS_ESTADO_DISC.get(nuevo_estado, nuevo_estado)})."


def eliminar_falta_disciplinaria(falta_id: int) -> None:
    conn = get_connection()
    row = conn.execute("SELECT evidencia_ruta FROM faltas_disciplinarias WHERE id = ?", (int(falta_id),)).fetchone()
    if row and row["evidencia_ruta"] and os.path.exists(row["evidencia_ruta"]):
        try:
            os.remove(row["evidencia_ruta"])
        except OSError:
            pass
    conn.execute("DELETE FROM notificaciones_log WHERE falta_id = ?", (int(falta_id),))
    conn.execute("DELETE FROM faltas_seguimiento_log WHERE falta_id = ?", (int(falta_id),))
    conn.execute("DELETE FROM faltas_disciplinarias WHERE id = ?", (int(falta_id),))
    conn.commit()
    conn.close()



def cargar_tablas():
    conn = get_connection()
    empresas = pd.read_sql_query("SELECT * FROM empresas_cliente ORDER BY nombre", conn)
    empleados = pd.read_sql_query("SELECT * FROM empleados WHERE activo = 1 ORDER BY codigo", conn)
    puestos = pd.read_sql_query(
        """
        SELECT p.*, e.nombre AS empresa_nombre,
               COALESCE(NULLIF(p.tarifa_cliente_hora, 0), e.tarifa_hora_facturada) AS tarifa_hora_facturada,
               COALESCE(u.nombre_completo, 'Sin asignar') AS supervisor_nombre
        FROM puestos_trabajo p
        JOIN empresas_cliente e ON p.empresa_id = e.id
        LEFT JOIN usuarios u ON p.supervisor_usuario_id = u.id
        ORDER BY p.localidad, p.nombre
        """,
        conn,
    )
    fichajes = pd.read_sql_query(
        """
        SELECT f.*, emp.nombre AS empleado, emp.codigo AS cod_empleado, emp.uid_rfid AS token_rfid, emp.tarifa_hora_base, emp.telegram_chat_id,
               p.nombre AS puesto, p.localidad,
               c.nombre AS empresa_cliente,
               COALESCE(NULLIF(p.tarifa_cliente_hora, 0), c.tarifa_hora_facturada) AS tarifa_hora_facturada
        FROM fichajes f
        JOIN empleados emp ON f.empleado_id = emp.id
        JOIN puestos_trabajo p ON f.puesto_id = p.id
        JOIN empresas_cliente c ON p.empresa_id = c.id
        ORDER BY f.id DESC
        """,
        conn,
    )
    faltas = pd.read_sql_query(
        """
        SELECT fd.*, emp.codigo AS cod_empleado, emp.nombre AS empleado,
               COALESCE(p.nombre, 'General') AS puesto,
               COALESCE(p.localidad, 'General') AS localidad,
               COALESCE(ec.nombre, 'General') AS empresa_cliente
        FROM faltas_disciplinarias fd
        JOIN empleados emp ON fd.empleado_id = emp.id
        LEFT JOIN puestos_trabajo p ON fd.puesto_id = p.id
        LEFT JOIN empresas_cliente ec ON p.empresa_id = ec.id
        ORDER BY fd.fecha DESC, fd.id DESC
        """,
        conn,
    )
    facturas = pd.read_sql_query(
        """
        SELECT fa.*, ec.nombre AS empresa_cliente
        FROM facturas_emitidas fa
        JOIN empresas_cliente ec ON fa.empresa_cliente_id = ec.id
        ORDER BY fa.id DESC
        """,
        conn,
    )
    localidades_df = pd.read_sql_query(
        "SELECT * FROM localidades ORDER BY nombre",
        conn,
    )
    herramientas_df = pd.read_sql_query(
        """
        SELECT h.*, e.codigo AS codigo_empleado, e.nombre AS nombre_empleado
        FROM herramientas_personal h
        LEFT JOIN empleados e ON h.empleado_id = e.id
        ORDER BY h.codigo
        """,
        conn,
    )
    conn.close()
    return empresas, empleados, puestos, fichajes, faltas, facturas, localidades_df, herramientas_df


def mostrar_login():
    st.markdown("<div class='login-page-marker' style='height: 0.4rem;'></div>", unsafe_allow_html=True)
    _, col_izq, col_der, _ = st.columns([0.08, 1.46, 1.46, 0.08], gap="large")

    with col_izq:
        st.markdown(
            f'''
            <div class="login-brand-card">
                <img src="{LOGO_SERVIP_DATA_URI}" class="login-brand-logo" alt="SERVIP SECURITY" />
                <div class="login-brand-title">SERVIP SECURITY</div>
                <div class="login-brand-sub">Servicios VIP y Seguridad de Eventos<br>Portal de Control Operativo</div>
                <span class="brand-pill" style="font-size: 0.85rem; padding: 0.25rem 1rem;">Acceso Autorizado · Rev. 3.2</span>
            </div>
            ''',
            unsafe_allow_html=True,
        )

    with col_der:
        with st.container(border=True):
            st.markdown(
                """
                <div class="login-form-header">
                    <div class="login-form-title">🔐 Iniciar Sesión</div>
                    <div class="login-form-sub">Ingresa tus credenciales de Administrador, Contadora, Supervisor o Vigilante</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            with st.form("form_login", border=False):
                user_in = st.text_input("Usuario", placeholder="Ej. C.Mendoza")
                pass_in = st.text_input("Contraseña", type="password", placeholder="••••••••")
                submitted = st.form_submit_button("Iniciar sesión", type="primary", use_container_width=True)

            if submitted:
                usuario = autenticar_usuario(user_in, pass_in)
                if usuario:
                    st.session_state["usuario_id"] = usuario["id"]
                    registrar_acceso_portal(usuario)
                    st.rerun()
                else:
                    st.error("Usuario o contraseña incorrectos, o cuenta desactivada.")



if "usuario_id" not in st.session_state:
    mostrar_login()
    st.stop()

usuario_actual = obtener_usuario_por_id(st.session_state["usuario_id"])
if not usuario_actual:
    st.session_state.clear()
    st.rerun()

permisos = usuario_actual["permisos"]
es_admin = usuario_actual["rol"] == "ADMIN"
es_empleado = usuario_actual["rol"] == "EMPLEADO"
emp_id_usuario = usuario_actual.get("empleado_id")

empresas_df, empleados_df, puestos_df, fichajes_df, faltas_df, facturas_df, localidades_df, herramientas_df = cargar_tablas()

GRUPOS_NAVEGACION = [
    ("🧭 Operación en Campo", ["control_operaciones", "monitor_garitas", "marcaje_movil"]),
    ("👤 Portal del Vigilante", ["mi_portal_horas", "mis_faltas", "notificaciones_vigilante", "reportar_incidencia", "solicitar_permiso"]),
    ("👥 Control de Personal", ["control_personal", "control_herramientas", "control_disciplinario", "enviar_notificaciones", "gestion_incidencias", "disponibilidad_permisos", "prediccion_ml"]),
    ("💼 Finanzas y Contabilidad", ["finanzas_contabilidad", "clientes_facturacion", "dashboard_costes"]),
    ("📡 Hardware y Alertas", ["hardware_rfid"]),
    ("🛠️ Administración", ["usuarios_permisos"]),
]

orden_secciones = [k for _, items in GRUPOS_NAVEGACION for k in items]
secciones_disponibles = [k for k in orden_secciones if permisos.get(k, False)]

if not secciones_disponibles:
    st.warning("Tu cuenta no tiene secciones habilitadas actualmente. Contacta con un Administrador.")
    st.stop()

if st.session_state.get("modulo_key") not in secciones_disponibles:
    st.session_state["modulo_key"] = secciones_disponibles[0]

modulo_key = st.session_state["modulo_key"]

cfg_portal = obtener_config_portal()
moneda_cod = cfg_portal["moneda_codigo"]
moneda_tasa = float(cfg_portal["tasa_moneda"])
moneda_sim = MONEDAS_DISPONIBLES[moneda_cod]["simbolo"]

moneda_sec_activa = bool(cfg_portal["moneda_sec_activa"])
moneda_sec_cod = cfg_portal["moneda_sec_codigo"]
moneda_sec_sim = MONEDAS_DISPONIBLES[moneda_sec_cod]["simbolo"]
tasa_sec_a_prin = float(cfg_portal["tasa_sec_a_principal"])

jornada_std = float(cfg_portal["jornada_std"])
factor_extra = float(cfg_portal["factor_extra"])
plus_noche = float(cfg_portal["plus_noche"])
telegram_token = cfg_portal["telegram_bot_token"]
exigir_selfie = bool(cfg_portal["exigir_selfie_movil"])
habilitar_descansos = bool(cfg_portal["habilitar_descansos"])
tolerancia_ausencia_min = int(cfg_portal["tolerancia_ausencia_min"])
telegram_chat_alertas = cfg_portal["telegram_chat_alertas"]


def conv(monto_eur: float) -> float:
    return round(float(monto_eur or 0.0) * moneda_tasa, 2)


def fmt_mon(monto_eur: float) -> str:
    val = conv(monto_eur)
    return f"{val:,.2f} {moneda_sim}"


def conv_sec(monto_eur: float) -> float:
    val_prin = conv(monto_eur)
    if tasa_sec_a_prin <= 0:
        return val_prin
    return round(val_prin / tasa_sec_a_prin, 2)


def fmt_mon_sec(monto_eur: float) -> str:
    val = conv_sec(monto_eur)
    return f"{val:,.2f} {moneda_sec_sim}"


def fmt_mon_modo(monto_eur: float, modo: str = "PRINCIPAL") -> str:
    if modo == "SECUNDARIA" and moneda_sec_activa:
        return fmt_mon_sec(monto_eur)
    if modo == "AMBAS" and moneda_sec_activa:
        return f"{fmt_mon(monto_eur)} ({fmt_mon_sec(monto_eur)})"
    return fmt_mon(monto_eur)


# Verificación automática de alertas de ausencia (+tolerancia min) para Supervisión y Administración
alertas_ausencia_activas = []
facturas_vencidas_alerta_df = pd.DataFrame()
if permisos.get("clientes_facturacion", False) and usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO", "CONTABLE"):
    facturas_vencidas_alerta_df = obtener_facturas_vencidas_resumen()

if usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO", "SUPERVISOR"):
    _conn_al = get_connection()
    alertas_ausencia_activas = verificar_alertas_ausencia_automaticas(
        _conn_al,
        tolerancia_default=tolerancia_ausencia_min,
        bot_token=telegram_token,
        chat_id_alertas=telegram_chat_alertas,
    )
    _conn_al.close()

st.sidebar.markdown(
    f'''
    <div class="brand-card">
        <img src="{LOGO_SERVIP_DATA_URI}" class="brand-logo" alt="SERVIP SECURITY" />
        <div class="brand-title">SERVIP SECURITY</div>
        <div class="brand-sub">Servicios VIP y Seguridad de Eventos</div>
        <span class="brand-pill">Rev. 3.2</span>
    </div>
    ''',
    unsafe_allow_html=True,
)

st.sidebar.markdown('<div class="nav-section-title">🧭 Navegación</div>', unsafe_allow_html=True)

for titulo_grupo, items_grupo in GRUPOS_NAVEGACION:
    habilitados_grupo = [k for k in items_grupo if k in secciones_disponibles]
    if not habilitados_grupo:
        continue
    esta_abierto = modulo_key in habilitados_grupo
    with st.sidebar.expander(titulo_grupo, expanded=esta_abierto):
        for sec_key in habilitados_grupo:
            es_activo = (modulo_key == sec_key)
            etiqueta_btn = SECCIONES_PORTAL[sec_key]["label"]
            if sec_key == "notificaciones_vigilante" and es_empleado:
                _df_ng_sb = filtrar_notificaciones_para_vigilante(
                    cargar_notificaciones_generales(),
                    emp_id_usuario,
                    usuario_actual.get("localidad_asignada", "Todas"),
                )
                if not _df_ng_sb.empty:
                    _leidas_sb = obtener_ids_notificaciones_leidas(usuario_actual["id"])
                    _sin_leer_sb = sum(1 for nid in _df_ng_sb["id"].tolist() if int(nid) not in _leidas_sb)
                    if _sin_leer_sb > 0:
                        etiqueta_btn = f"{etiqueta_btn} ({_sin_leer_sb})"
            elif sec_key == "gestion_incidencias" and not es_empleado:
                _df_inc_sb = cargar_incidencias_puesto()
                if not _df_inc_sb.empty:
                    if usuario_actual["rol"] == "SUPERVISOR":
                        _pend_inc_sb = int((_df_inc_sb["recibido_supervisor"] == 0).sum())
                    else:
                        _pend_inc_sb = int((_df_inc_sb["recibido_admin_interno"] == 0).sum())
                    if _pend_inc_sb > 0:
                        etiqueta_btn = f"{etiqueta_btn} ({_pend_inc_sb})"
            elif sec_key == "disponibilidad_permisos" and not es_empleado:
                _df_pa_sb = cargar_permisos_ausencias()
                if not _df_pa_sb.empty:
                    _pend_pa_sb = int((_df_pa_sb["estado"] == "PENDIENTE").sum())
                    if _pend_pa_sb > 0:
                        etiqueta_btn = f"{etiqueta_btn} ({_pend_pa_sb})"
            elif sec_key == "control_disciplinario" and not es_empleado and not faltas_df.empty:
                if "estado_seguimiento" in faltas_df.columns:
                    _n_disc_ab = int((faltas_df["estado_seguimiento"].fillna("ABIERTA") != "CERRADA").sum())
                    if _n_disc_ab > 0:
                        etiqueta_btn = f"{etiqueta_btn} ({_n_disc_ab})"
            elif sec_key == "clientes_facturacion" and not facturas_vencidas_alerta_df.empty:
                etiqueta_btn = f"{etiqueta_btn} ({len(facturas_vencidas_alerta_df)} venc.)"
            elif sec_key == "marcaje_movil" and usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO", "SUPERVISOR"):
                _n_al_sb = len(alertas_ausencia_activas)
                _df_sc_sb = cargar_solicitudes_correccion_ponche()
                _n_cor_sb = int((_df_sc_sb["estado"] == "PENDIENTE").sum()) if (not _df_sc_sb.empty and usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO")) else 0
                _tot_att_sb = _n_al_sb + _n_cor_sb
                if _tot_att_sb > 0:
                    etiqueta_btn = f"{etiqueta_btn} ({_tot_att_sb})"
            if st.button(
                etiqueta_btn,
                key=f"nav_btn_{sec_key}",
                type="primary" if es_activo else "secondary",
                use_container_width=True,
            ):
                st.session_state["modulo_key"] = sec_key
                st.rerun()

st.sidebar.divider()
rol_meta = {
    "ADMIN": ("👑 Admin Principal", "role-admin"),
    "CONTABLE": ("💼 Contadora", "role-conta"),
    "ADMIN_INTERNO": ("🧭 Admin Interno", "role-super"),
    "SUPERVISOR": ("🛡️ Supervisor", "role-super"),
    "EMPLEADO": ("🦺 Vigilante", "role-emp"),
}.get(usuario_actual["rol"], (usuario_actual["rol"], "role-emp"))

zona_txt = (
    "Acceso Global (Todas las localidades)"
    if usuario_actual["localidad_asignada"].lower() == "todas"
    else f"Localidad asignada: {usuario_actual['localidad_asignada']}"
)

st.sidebar.markdown(
    f'''
    <div class="profile-card">
        <div class="profile-header">
            <span class="profile-name">👤 {usuario_actual['nombre_completo']}</span>
            <span class="profile-user">@{usuario_actual['username']}</span>
        </div>
        <div class="profile-zone">{zona_txt}</div>
        <span class="role-pill {rol_meta[1]}">{rol_meta[0]}</span>
    </div>
    ''',
    unsafe_allow_html=True,
)

st.sidebar.markdown('<div class="logout-anchor"></div>', unsafe_allow_html=True)
if st.sidebar.button("🚪 Cerrar Sesión", key="btn_cerrar_sesion", use_container_width=True):
    st.session_state.clear()
    st.rerun()


# Aviso prioritario de puestos sin ponche (+tolerancia min) visible al entrar para Supervisión y Administración
if usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO", "SUPERVISOR") and alertas_ausencia_activas:
    import html as _html_al_top
    zona_u_al = (usuario_actual.get("localidad_asignada") or "Todas").strip()
    alertas_mostrar_top = (
        alertas_ausencia_activas
        if zona_u_al.lower() == "todas"
        else [a for a in alertas_ausencia_activas if str(a.get("localidad") or "").lower() == zona_u_al.lower()]
    )
    if alertas_mostrar_top:
        ahora_b_dt = datetime.now()
        items_html_top = []
        for a_top in alertas_mostrar_top[:4]:
            try:
                hh_a, mm_a = [int(x) for x in str(a_top["hora_esperada"]).split(":")[:2]]
                esp_dt = ahora_b_dt.replace(hour=hh_a, minute=mm_a, second=0, microsecond=0)
                min_dem = max(int(a_top.get("tolerancia_min") or 15), int((ahora_b_dt - esp_dt).total_seconds() // 60))
            except Exception:
                min_dem = int(a_top.get("tolerancia_min") or 15)
            items_html_top.append(
                f"<div class='att-alert-item'>• <b>{_html_al_top.escape(str(a_top['empleado_nombre']))}</b> "
                f"({_html_al_top.escape(str(a_top['empleado_codigo']))}) — "
                f"📍 <b>[{_html_al_top.escape(str(a_top['localidad']))}] {_html_al_top.escape(str(a_top['puesto_nombre']))}</b> · "
                f"Entrada programada <b>{_html_al_top.escape(str(a_top['hora_esperada']))}</b> "
                f"(<b>+{min_dem} min sin ponche</b>)</div>"
            )
        extra_cnt = len(alertas_mostrar_top) - 4
        extra_txt = f"<div class='att-alert-item'><i>...y {extra_cnt} puesto(s) más sin ponche.</i></div>" if extra_cnt > 0 else ""

        cb_al1, cb_al2 = st.columns([4.2, 1.15], vertical_alignment="center")
        cb_al1.markdown(
            (
                '<div class="att-alert-banner">'
                f'<div class="att-alert-title">🚨 ALERTA PRIORITARIA DE AUSENCIA — {len(alertas_mostrar_top)} Puesto(s) sin ponche tras tolerancia</div>'
                f"{''.join(items_html_top)}{extra_txt}"
                '</div>'
            ),
            unsafe_allow_html=True,
        )
        if cb_al2.button("🚨 Atender alertas", key="btn_top_go_alertas_aus", type="primary", use_container_width=True):
            st.session_state["modulo_key"] = "marcaje_movil"
            st.session_state["att_subvista"] = "alertas"
            st.rerun()



# Alerta automática prioritaria de facturas vencidas para Finanzas y Administración
if (
    not facturas_vencidas_alerta_df.empty
    and modulo_key != "clientes_facturacion"
    and permisos.get("clientes_facturacion", False)
    and usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO", "CONTABLE")
):
    import html as _html_fv_top
    items_fv_h = []
    for _, fvr in facturas_vencidas_alerta_df.head(3).iterrows():
        mc_v = str(fvr.get("moneda_codigo") or moneda_cod)
        sim_v = MONEDAS_DISPONIBLES.get(mc_v, MONEDAS_DISPONIBLES[moneda_cod])["simbolo"]
        sal_v = float(fvr["saldo_pendiente"]) * (moneda_tasa if mc_v == "BASE_EUR" else 1.0)
        items_fv_h.append(
            f"<div class='crm-overdue-item'>• <b>{_html_fv_top.escape(str(fvr['empresa_cliente']))}</b> — "
            f"Factura <b>{_html_fv_top.escape(str(fvr['numero_factura']))}</b> · "
            f"Venció el <b>{str(fvr['fecha_vencimiento'])[:10]}</b> "
            f"(<b>{int(fvr['dias_vencida'])} día(s) de atraso</b>) · "
            f"Saldo: <b>{sal_v:,.2f} {sim_v}</b></div>"
        )
    extra_fv = len(facturas_vencidas_alerta_df) - 3
    extra_fv_h = f"<div class='crm-overdue-item'><i>...y {extra_fv} factura(s) vencida(s) más.</i></div>" if extra_fv > 0 else ""
    cfv1, cfv2 = st.columns([4.2, 1.15], vertical_alignment="center")
    cfv1.markdown(
        '<div class="crm-overdue-banner">'
        f'<div class="crm-overdue-title">🚨 ALERTA DE COBRANZA — {len(facturas_vencidas_alerta_df)} Factura(s) Vencida(s) Pendiente(s) de Pago</div>'
        f'{"".join(items_fv_h)}{extra_fv_h}'
        '</div>',
        unsafe_allow_html=True,
    )
    if cfv2.button("🧾 Gestionar Cobros", key="btn_top_go_vencidas", type="primary", use_container_width=True):
        st.session_state["modulo_key"] = "clientes_facturacion"
        st.session_state["cf_subvista"] = "facturas"
        st.rerun()

if modulo_key == "control_operaciones":
    import html as _html_ops

    es_solo_consulta_ops = (usuario_actual["rol"] == "CONTABLE")
    puede_editar_ops = usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO", "SUPERVISOR")

    turnos_ops_df = cargar_turnos_programados(solo_activos=True)
    permisos_ops_df = cargar_permisos_ausencias()
    alertas_ops_df = cargar_alertas_ausencia(solo_hoy=False)
    usuarios_ops_lista = listar_usuarios()
    supervisores_ops = [
        u for u in usuarios_ops_lista
        if u["rol"] in ("SUPERVISOR", "ADMIN_INTERNO", "ADMIN") and int(u.get("activo") or 0) == 1
    ]

    hoy_ops = date.today()
    if "ops_lunes_semana" not in st.session_state:
        st.session_state["ops_lunes_semana"] = hoy_ops - timedelta(days=hoy_ops.weekday())
    lunes_sem = st.session_state["ops_lunes_semana"]
    domingo_sem = lunes_sem + timedelta(days=6)

    # Cabecera + navegación de sub-vistas limpias
    st.title("🛰️ Control de Operaciones — Puestos y Cobertura")

    ops_vistas = ["tablero", "servicios", "radar"]
    ops_etq = {
        "tablero": "📋 Tablero Semanal de Operaciones",
        "servicios": "🛡️ Cobertura y Consignas",
        "radar": "🚨 Radar de Cobertura y Sustituciones",
    }
    if st.session_state.get("ops_subvista") not in ops_vistas:
        st.session_state["ops_subvista"] = "tablero"

    c_onav = st.columns(len(ops_vistas), gap="small")
    for idx_ov, ov_k in enumerate(ops_vistas):
        if c_onav[idx_ov].button(
            ops_etq[ov_k],
            key=f"ops_subnav_{ov_k}",
            type="primary" if st.session_state["ops_subvista"] == ov_k else "secondary",
            use_container_width=True,
        ):
            st.session_state["ops_subvista"] = ov_k
            st.rerun()

    if es_solo_consulta_ops:
        st.info("👁️ **Modo Consulta Contable:** Puedes consultar puestos contratados, tarifas cobradas al cliente y vigencias de servicio.")

    # Barra de navegación semanal estilo Command Station (Previous week | Current week | Next week)
    with st.container(border=True):
        wn1, wn2, wn3 = st.columns([1.0, 2.2, 1.0], vertical_alignment="center")
        if wn1.button("◀ Semana anterior", key="ops_prev_week", use_container_width=True):
            st.session_state["ops_lunes_semana"] = lunes_sem - timedelta(days=7)
            st.rerun()
        rango_sem_txt = (
            f"{lunes_sem.day:02d} {MESES_ES[lunes_sem.month]} – "
            f"{domingo_sem.day:02d} {MESES_ES[domingo_sem.month]} {domingo_sem.year}"
        )
        if wn2.button(f"📅 Semana actual ({rango_sem_txt})", key="ops_cur_week", use_container_width=True):
            st.session_state["ops_lunes_semana"] = hoy_ops - timedelta(days=hoy_ops.weekday())
            st.rerun()
        if wn3.button("Semana siguiente ▶", key="ops_next_week", use_container_width=True):
            st.session_state["ops_lunes_semana"] = lunes_sem + timedelta(days=7)
            st.rerun()

        # Filtros operativos (Localidad, Cliente, Supervisor)
        locs_ops = ["Todas"] + sorted(set(puestos_df["localidad"].dropna().tolist()) | set(localidades_df["nombre"].dropna().tolist()))
        zona_def_ops = usuario_actual.get("localidad_asignada", "Todas")
        idx_loc_ops = locs_ops.index(zona_def_ops) if zona_def_ops in locs_ops else 0
        cli_ops_opts = ["Todos"] + sorted(puestos_df["empresa_nombre"].dropna().unique().tolist())
        sup_ops_opts = ["Todos"] + sorted(puestos_df["supervisor_nombre"].dropna().unique().tolist())

        fo1, fo2, fo3, fo4 = st.columns([1.0, 1.15, 1.15, 0.9])
        f_loc_ops = fo1.selectbox("📍 Localidad", locs_ops, index=idx_loc_ops, key="ops_f_loc")
        f_cli_ops = fo2.selectbox("🏢 Cliente", cli_ops_opts, key="ops_f_cli")
        f_sup_ops = fo3.selectbox("🛡️ Supervisor", sup_ops_opts, key="ops_f_sup")
        f_est_ops = fo4.selectbox("Estado servicio", ["Activos", "Todos", "SUSPENDIDO", "FINALIZADO"], key="ops_f_est")

    puestos_fil_ops = puestos_df.copy()
    if f_loc_ops != "Todas":
        puestos_fil_ops = puestos_fil_ops[puestos_fil_ops["localidad"] == f_loc_ops]
    if f_cli_ops != "Todos":
        puestos_fil_ops = puestos_fil_ops[puestos_fil_ops["empresa_nombre"] == f_cli_ops]
    if f_sup_ops != "Todos":
        puestos_fil_ops = puestos_fil_ops[puestos_fil_ops["supervisor_nombre"] == f_sup_ops]
    if f_est_ops == "Activos":
        puestos_fil_ops = puestos_fil_ops[puestos_fil_ops["estado_servicio"].fillna("ACTIVO") == "ACTIVO"]
    elif f_est_ops != "Todos":
        puestos_fil_ops = puestos_fil_ops[puestos_fil_ops["estado_servicio"] == f_est_ops]

    eval_ops = evaluar_tablero_operaciones_semana(
        puestos_df_in=puestos_fil_ops,
        turnos_df_in=turnos_ops_df,
        fichajes_df_in=fichajes_df,
        permisos_df_in=permisos_ops_df,
        alertas_df_in=alertas_ops_df,
        lunes_semana=lunes_sem,
        jornada_estandar_h=jornada_std,
    )

    # Franja de 5 KPIs de Cobertura de Puestos
    ok1, ok2, ok3, ok4, ok5 = st.columns(5)
    ok1.metric("🟢 Puestos Cubiertos", f"{eval_ops['puestos_cubiertos']} / {len(puestos_fil_ops)}")
    ok2.metric("⬜ Espacios Sin Cubrir", len(eval_ops["huecos"]))
    ok3.metric("🔴 No Han Llegado", len(eval_ops["no_llegaron"]))
    ok4.metric("🟡 Requieren Sustitución", len(eval_ops["sustituciones"]))
    ok5.metric("⚡ Horas Adicionales", len(eval_ops["extras"]))

    ops_subvista = st.session_state["ops_subvista"]

    # ==========================================================================
    # SUBVISTA 1: TABLERO SEMANAL DE OPERACIONES (Estilo Command Station)
    # ==========================================================================
    if ops_subvista == "tablero":
        # Leyenda de colores limpia en una sola línea HTML (sin líneas en blanco)
        st.markdown(
            '<div class="ops-legend-bar">'
            '<b>🎨 Qué significan los colores:</b>'
            '<span><span class="ops-lswatch" style="background:#15803d;"></span>Cubierto / Cumplido</span>'
            '<span><span class="ops-lswatch" style="background:#2563eb;"></span>En servicio ahora / Programado</span>'
            '<span><span class="ops-lswatch" style="background:#d97706;"></span>Requiere sustitución</span>'
            '<span><span class="ops-lswatch" style="background:#0f766e;"></span>⚡ Horas adicionales</span>'
            '<span><span class="ops-lswatch" style="background:#dc2626;"></span>No ha llegado</span>'
            '<span><span class="ops-lswatch" style="background:#fff7ed; border:1.5px dashed #f97316;"></span>Sin cubrir (vacante)</span>'
            '</div>',
            unsafe_allow_html=True,
        )

        if puestos_fil_ops.empty:
            st.info("No hay puestos o servicios que coincidan con los filtros seleccionados. Crea uno en la pestaña '🏢 Puestos y Servicios Contratados'.")
        else:
            dias_sem = eval_ops["dias"]
            th_days = []
            for d_i in dias_sem:
                cls_th = "ops-th-today" if d_i == hoy_ops else ""
                th_days.append(
                    f'<th class="{cls_th}">{DIAS_LARGO_ES[d_i.weekday()][:3].upper()}<br>'
                    f'<span style="font-weight:600; font-size:0.69rem;">{d_i.day:02d} {MESES_ES[d_i.month]}</span></th>'
                )

            trs_html = []
            bloques_catalogo = []
            for _, pr in puestos_fil_ops.iterrows():
                pid = int(pr["id"])
                v_req_p = max(1, int(pr.get("vigilantes_requeridos") or 1))
                tc_lbl_p = {
                    "24H_2X12": "24h (2×12h)",
                    "24H_3X8": "24h (3×8h)",
                    "DIURNO": "Diurno",
                    "NOCTURNO": "Nocturno",
                    "PERSONALIZADO": "Pers.",
                }.get(str(pr.get("tipo_cobertura") or "24H_2X12"), "24h")
                dir_p = str(pr.get("direccion") or pr.get("localidad") or "")
                site_cell = (
                    '<td class="ops-site-td">'
                    f'<div class="ops-site-name">{_html_ops.escape(str(pr["nombre"]))}</div>'
                    f'<div class="ops-site-cli">🏢 {_html_ops.escape(str(pr["empresa_nombre"]))}</div>'
                    f'<div class="ops-site-addr">📍 {_html_ops.escape(dir_p[:62])}</div>'
                    f'<span class="ops-site-meta">{tc_lbl_p} · {v_req_p} vig.</span> '
                    f'<span class="ops-site-meta">🛡️ {_html_ops.escape(str(pr["supervisor_nombre"]).split()[0])}</span>'
                    '</td>'
                )

                tds_dias = []
                for d_i in dias_sem:
                    d_iso = d_i.isoformat()
                    blks = eval_ops["matriz"].get(pid, {}).get(d_iso, [])
                    chips_h = []
                    for b in blks:
                        bloques_catalogo.append(b)
                        nom_corto = (
                            "⚠️ SIN CUBRIR"
                            if b["estado_visual"] == "SIN_CUBRIR"
                            else _nombre_corto_avatar(b["empleado_nombre"])
                        )
                        punto_live = "• " if b.get("en_servicio") else ""
                        chips_h.append(
                            f'<div class="ops-chip {b["css_class"]}" title="{_html_ops.escape(b["detalle"])}">'
                            f'<div class="ops-chip-top"><span>{punto_live}{_html_ops.escape(nom_corto)}</span>'
                            f'<span>{b["hora_inicio"]}–{b["hora_fin"]}</span></div>'
                            f'<div class="ops-chip-sub">{_html_ops.escape(b["badge"])}</div>'
                            '</div>'
                        )
                    tds_dias.append(f"<td>{''.join(chips_h)}</td>")
                trs_html.append(f"<tr>{site_cell}{''.join(tds_dias)}</tr>")

            board_html = (
                '<div class="ops-board-scroll">'
                '<table class="ops-table">'
                f'<thead><tr><th class="ops-th-site">🏢 PUESTO / SERVICIO</th>{"".join(th_days)}</tr></thead>'
                f'<tbody>{"".join(trs_html)}</tbody>'
                '</table></div>'
            )
            st.markdown(board_html, unsafe_allow_html=True)

            # ------------------------------------------------------------------
            # PANEL DE ACCIÓN RÁPIDA SOBRE TURNO / HUECO (Menú contextual Command Station)
            # ------------------------------------------------------------------
            st.subheader("🎛️ Acciones Rápidas sobre Turno o Espacio Vacante")
            with st.container(border=True):
                pa1, pa2, pa3 = st.columns([1.4, 1.0, 1.8])
                p_act_id = pa1.selectbox(
                    "1. Puesto / Servicio",
                    puestos_fil_ops["id"].tolist(),
                    format_func=lambda x: f"[{puestos_fil_ops.loc[puestos_fil_ops['id'] == x, 'localidad'].values[0]}] {puestos_fil_ops.loc[puestos_fil_ops['id'] == x, 'nombre'].values[0]}",
                    key="ops_act_puesto",
                )
                d_act_iso = pa2.selectbox(
                    "2. Día de la semana",
                    [d.isoformat() for d in dias_sem],
                    index=min(6, max(0, (hoy_ops - lunes_sem).days)) if lunes_sem <= hoy_ops <= domingo_sem else 0,
                    format_func=lambda s: f"{DIAS_LARGO_ES[date.fromisoformat(s).weekday()]} {date.fromisoformat(s).strftime('%d/%m')}",
                    key="ops_act_dia",
                )
                blks_celda_sel = eval_ops["matriz"].get(int(p_act_id), {}).get(d_act_iso, [])
                puesto_sel_row = puestos_fil_ops.loc[puestos_fil_ops["id"] == p_act_id].iloc[0]

                if not blks_celda_sel:
                    pa3.info("No hay franjas en este día. Agrega una abajo.")
                    blk_sel = None
                else:
                    idx_blk = pa3.selectbox(
                        "3. Turno / Franja",
                        list(range(len(blks_celda_sel))),
                        format_func=lambda i: (
                            f"{blks_celda_sel[i]['hora_inicio']}–{blks_celda_sel[i]['hora_fin']} · "
                            f"{blks_celda_sel[i]['empleado_nombre']} ({blks_celda_sel[i]['badge']})"
                        ),
                        key="ops_act_blk",
                    )
                    blk_sel = blks_celda_sel[int(idx_blk)]

                if blk_sel is not None:
                    d_sel_obj = date.fromisoformat(d_act_iso)
                    _tar_ops_txt = (
                        f" · **Tarifa:** {fmt_mon(float(puesto_sel_row['tarifa_hora_facturada']))}/h"
                        if usuario_actual["rol"] in ("ADMIN", "CONTABLE") else ""
                    )
                    st.caption(
                        f"**Estado:** {blk_sel['badge']} — {blk_sel['detalle']} · "
                        f"**Cliente:** {puesto_sel_row['empresa_nombre']}{_tar_ops_txt}"
                    )

                    col_acc_izq, col_acc_der = st.columns([1.45, 1.0], gap="medium")

                    # Columna izquierda: Asignar / Sustituir vigilante + Quitar / Eliminar
                    with col_acc_izq:
                        if puede_editar_ops:
                            st.markdown("**🔄 Asignar o Sustituir Vigilante**")
                            disp_df = listar_vigilantes_disponibles_para_fecha(
                                empleados_df, permisos_ops_df, turnos_ops_df, d_sel_obj, excluir_emp_id=blk_sel.get("empleado_id")
                            )
                            if disp_df.empty:
                                st.warning("No hay vigilantes activos libres sin permiso aprobado para esta fecha.")
                            else:
                                as1, as2 = st.columns([1.6, 1.0])
                                emp_reemp_id = as1.selectbox(
                                    "Vigilante disponible",
                                    disp_df["id"].tolist(),
                                    format_func=lambda eid: (
                                        f"{disp_df.loc[disp_df['id'] == eid, 'codigo'].values[0]} — "
                                        f"{disp_df.loc[disp_df['id'] == eid, 'nombre'].values[0]} "
                                        f"[{disp_df.loc[disp_df['id'] == eid, 'disponibilidad_tag'].values[0]}]"
                                    ),
                                    key="ops_reemp_sel",
                                )
                                alcance_asig = as2.radio(
                                    "Alcance",
                                    ["Solo ese día", "Permanente"],
                                    horizontal=True,
                                    key="ops_reemp_alc",
                                )
                                nota_reemp = st.text_input(
                                    "Nota / motivo del cambio (opcional)",
                                    placeholder="Ej. Cubre licencia médica / Asignación fija de puesto",
                                    key="ops_reemp_nota",
                                )
                                b_as1, b_as2, b_as3 = st.columns(3)
                                if b_as1.button("🔄 Asignar / Sustituir", key="ops_btn_do_assign", type="primary", use_container_width=True):
                                    ok_a, msg_a = asignar_o_sustituir_turno_operacion(
                                        turno_id=blk_sel["turno_id"],
                                        puesto_id=int(p_act_id),
                                        nuevo_empleado_id=int(emp_reemp_id),
                                        fecha_objetivo=d_sel_obj,
                                        hora_inicio=blk_sel["hora_inicio"],
                                        hora_fin=blk_sel["hora_fin"],
                                        solo_ese_dia=(alcance_asig == "Solo ese día"),
                                        nota=nota_reemp,
                                        creado_por=usuario_actual["username"],
                                        tolerancia_min=tolerancia_ausencia_min,
                                    )
                                    if ok_a:
                                        st.success(msg_a)
                                        st.rerun()
                                    else:
                                        st.error(msg_a)

                                if blk_sel["turno_id"] is not None and blk_sel["empleado_id"] is not None:
                                    if b_as2.button("🚫 Quitar asignación", key="ops_btn_unassign", use_container_width=True):
                                        ok_u, msg_u = quitar_asignacion_turno_operacion(int(blk_sel["turno_id"]))
                                        if ok_u:
                                            st.warning(msg_u)
                                            st.rerun()
                                if blk_sel["turno_id"] is not None:
                                    if b_as3.button("🗑️ Eliminar turno", key="ops_btn_del_shift", use_container_width=True):
                                        eliminar_turno_programado(int(blk_sel["turno_id"]))
                                        st.success("Programación de turno eliminada.")
                                        st.rerun()

                            # Ponche directo de Admin (Admin clock in / Clock out de la imagen)
                            if blk_sel["empleado_id"] is not None:
                                st.markdown("**⏱️ Ponche Directo (Admin / Supervisión)**")
                                pc1, pc2 = st.columns(2)
                                if pc1.button("🟢 Ponchar Entrada (Admin)", key="ops_btn_admin_in", use_container_width=True):
                                    ok_pi, msg_pi = ponchar_admin_desde_operaciones(
                                        int(blk_sel["empleado_id"]), int(p_act_id), "ENTRADA",
                                        jornada_std, factor_extra, plus_noche, usuario_actual["nombre_completo"],
                                    )
                                    if ok_pi:
                                        st.success(msg_pi)
                                        st.rerun()
                                    else:
                                        st.warning(msg_pi)
                                if pc2.button("🔴 Ponchar Salida (Admin)", key="ops_btn_admin_out", use_container_width=True):
                                    ok_po, msg_po = ponchar_admin_desde_operaciones(
                                        int(blk_sel["empleado_id"]), int(p_act_id), "SALIDA",
                                        jornada_std, factor_extra, plus_noche, usuario_actual["nombre_completo"],
                                    )
                                    if ok_po:
                                        st.success(msg_po)
                                        st.rerun()
                                    else:
                                        st.warning(msg_po)

                    # Columna derecha: Detalles del servicio, ubicación, contacto e incidencias del puesto
                    with col_acc_der:
                        st.markdown("**📄 Detalles y Condiciones del Servicio**")
                        st.markdown(
                            f"- **Cliente:** {puesto_sel_row['empresa_nombre']}\n"
                            f"- **Dirección:** {puesto_sel_row.get('direccion') or puesto_sel_row['localidad']}\n"
                            f"- **Contacto:** {puesto_sel_row.get('contacto_nombre') or '—'} ({puesto_sel_row.get('contacto_telefono') or '—'})\n"
                            f"- **Horario contratado:** {puesto_sel_row.get('horario_contratado') or '24 horas'}\n"
                            f"- **Vigencia:** `{puesto_sel_row.get('fecha_inicio_servicio') or '—'}` → `{puesto_sel_row.get('fecha_fin_servicio') or '—'}`\n"
                            f"- **Geocerca / QR:** `{puesto_sel_row['latitud']:.5f}, {puesto_sel_row['longitud']:.5f}` (±{puesto_sel_row['radio_metros']:.0f} m) · `{puesto_sel_row['codigo_qr']}`\n"
                            f"- **Condiciones:** {puesto_sel_row.get('condiciones_particulares') or 'Sin consignas especiales.'}"
                        )
                        inc_p_ops = cargar_incidencias_puesto()
                        n_inc_p = int((inc_p_ops["puesto_id"] == int(p_act_id)).sum()) if not inc_p_ops.empty else 0
                        if permisos.get("gestion_incidencias", False):
                            if st.button(f"🚨 Ver incidencias del puesto ({n_inc_p})", key="ops_btn_go_inc", use_container_width=True):
                                st.session_state["modulo_key"] = "gestion_incidencias"
                                st.rerun()

            # Programar nuevo turno rápido (trasladado desde Asistencia y Ponche para evitar repeticiones)
            if puede_editar_ops:
                with st.expander("➕ Programar nuevo turno / horario en un puesto", expanded=False):
                    _mostrar_aviso_form("form_ops_nuevo_turno")
                    _r_form_ops_nuevo_turno = _form_rev("form_ops_nuevo_turno")
                    with st.form(f"form_ops_nuevo_turno_{_r_form_ops_nuevo_turno}"):
                        nt1, nt2, nt3 = st.columns([1.3, 1.3, 0.85])
                        opc_emp_nt = [None] + empleados_df["id"].tolist()
                        nt_emp = nt1.selectbox(
                            "Vigilante (o dejar Sin cubrir)",
                            opc_emp_nt,
                            format_func=lambda x: "⚠️ Dejar vacante (Sin cubrir)" if x is None else (
                                f"{empleados_df.loc[empleados_df['id'] == x, 'codigo'].values[0]} — {empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}"
                            ),
                        )
                        nt_pue = nt2.selectbox(
                            "Puesto / Servicio *",
                            puestos_df["id"].tolist(),
                            format_func=lambda x: f"[{puestos_df.loc[puestos_df['id'] == x, 'localidad'].values[0]}] {puestos_df.loc[puestos_df['id'] == x, 'nombre'].values[0]}",
                        )
                        nt_tol = nt3.number_input("Tolerancia (min)", min_value=1, max_value=120, value=int(tolerancia_ausencia_min), step=5)

                        nt4, nt5, nt_tc, nt6 = st.columns([0.9, 0.9, 1.1, 1.4])
                        nt_hi = nt4.time_input("Entrada *", value=datetime.now().replace(hour=6, minute=0, second=0, microsecond=0).time())
                        nt_hf = nt5.time_input("Salida *", value=datetime.now().replace(hour=18, minute=0, second=0, microsecond=0).time())
                        nt_tipo = nt_tc.selectbox(
                            "Tipo turno *",
                            ["AUTO", "DIURNO", "NOCTURNO"],
                            format_func=lambda v: {"AUTO": "Automático", "DIURNO": "🟢 Normal Diurno", "NOCTURNO": "🟣 Normal Nocturno"}[v],
                        )
                        nt_dias = nt6.multiselect(
                            "Días recurrentes",
                            [d[0] for d in DIAS_SEMANA_ES],
                            default=[0, 1, 2, 3, 4, 5, 6],
                            format_func=lambda d: dict(DIAS_SEMANA_ES)[d],
                        )

                        nt7, nt8, nt9 = st.columns([0.9, 1.0, 1.5], vertical_alignment="bottom")
                        nt_punt = nt7.checkbox("Solo fecha puntual", value=False)
                        nt_fesp = nt8.date_input("Fecha puntual", value=hoy_ops)
                        nt_nota = nt9.text_input("Notas del turno", placeholder="Ej. Refuerzo nocturno / relevo...")

                        if st.form_submit_button("💾 Guardar Turno en el Tablero", type="primary", use_container_width=True):
                            ok_nt, msg_nt = guardar_turno_programado(
                                empleado_id=nt_emp,
                                puesto_id=int(nt_pue),
                                fecha_especifica=nt_fesp.isoformat() if nt_punt else "",
                                dias_semana=nt_dias,
                                hora_inicio=nt_hi.strftime("%H:%M"),
                                hora_fin=nt_hf.strftime("%H:%M"),
                                tolerancia_min=int(nt_tol),
                                requiere_gps=True,
                                notas=nt_nota,
                                creado_por=usuario_actual["username"],
                                tipo_turno=nt_tipo,
                            )
                            if ok_nt:
                                _reset_form_y_avisar("form_ops_nuevo_turno", msg_nt)
                                st.rerun()
                            else:
                                st.error(msg_nt)

    # ==========================================================================
    # SUBVISTA 2: COBERTURA OPERATIVA Y CONSIGNAS POR PUESTO (Sin duplicar alta física ni tarifas)
    # ==========================================================================
    elif ops_subvista == "servicios":
        st.subheader("Cobertura Operativa y Consignas por Puesto")
        st.caption(
            "Configura aquí los turnos requeridos (24h, diurno, nocturno o personalizado), la dotación por turno y las consignas de cada puesto. "
            "El alta de localidades, garitas físicas y geocercas GPS se centraliza en **🛠️ Administración**, y las tarifas/contratos en **🧾 Clientes y Facturación**."
        )

        if puestos_fil_ops.empty:
            st.info("No hay puestos registrados con los filtros actuales.")
        else:
            asig_por_puesto = {}
            if not turnos_ops_df.empty:
                for _, tr in turnos_ops_df.iterrows():
                    if pd.notna(tr.get("empleado_id")):
                        pid_t = int(tr["puesto_id"])
                        asig_por_puesto.setdefault(pid_t, set()).add(str(tr["nombre_empleado"]))

            v_srv = puestos_fil_ops.copy()
            v_srv["Empleados Asignados"] = v_srv["id"].apply(
                lambda pid: ", ".join(sorted(asig_por_puesto.get(int(pid), []))) or "⚠️ Sin asignar"
            )
            cols_ops_tbl = [
                "nombre", "empresa_nombre", "localidad",
                "horario_contratado", "vigilantes_requeridos",
                "Empleados Asignados", "supervisor_nombre", "estado_servicio",
            ]
            ren_ops_tbl = {
                "nombre": "Puesto / Garita",
                "empresa_nombre": "Cliente",
                "localidad": "Localidad",
                "horario_contratado": "Horario de Cobertura",
                "vigilantes_requeridos": "Vig./Turno",
                "supervisor_nombre": "Supervisor",
                "estado_servicio": "Estado",
            }
            if usuario_actual["rol"] in ("ADMIN", "CONTABLE"):
                v_srv["Tarifa Cliente"] = v_srv["tarifa_hora_facturada"].apply(lambda x: f"{fmt_mon(x)}/h")
                cols_ops_tbl.insert(7, "Tarifa Cliente")

            st.dataframe(
                v_srv[cols_ops_tbl].rename(columns=ren_ops_tbl),
                use_container_width=True,
                hide_index=True,
            )

        if puede_editar_ops:
            st.subheader("⚙️ Configurar Cobertura, Dotación y Consignas de un Puesto")
            if puestos_df.empty:
                st.warning("Aún no existen garitas/puestos registrados en el catálogo.")
                if permisos.get("usuarios_permisos", False):
                    if st.button("📍 Ir a Administración → Localidades y Garitas para crear el primero", key="ops_go_adm_garita_empty", type="primary"):
                        st.session_state["modulo_key"] = "usuarios_permisos"
                        st.rerun()
            else:
                puesto_edit_id = st.selectbox(
                    "Selecciona el puesto a configurar",
                    puestos_df["id"].tolist(),
                    format_func=lambda x: (
                        f"[{puestos_df.loc[puestos_df['id'] == x, 'localidad'].values[0]}] "
                        f"{puestos_df.loc[puestos_df['id'] == x, 'nombre'].values[0]} — "
                        f"{puestos_df.loc[puestos_df['id'] == x, 'empresa_nombre'].values[0]}"
                    ),
                    key="ops_srv_edit_sel",
                )
                puesto_edit_obj = puestos_df.loc[puestos_df["id"] == puesto_edit_id].iloc[0]

                if permisos.get("usuarios_permisos", False):
                    gp1, gp2 = st.columns([1.8, 1.2])
                else:
                    gp1, gp2 = st.columns([1.0, 0.01])

                if gp1.button("⚡ Generar plantilla semanal de turnos según cobertura", key="ops_btn_gen_tpl", use_container_width=True):
                    ok_g, msg_g = generar_plantilla_turnos_servicio(
                        int(puesto_edit_id),
                        tolerancia_min=tolerancia_ausencia_min,
                        creado_por=usuario_actual["username"],
                    )
                    if ok_g:
                        _reset_form_y_avisar("form_ops_cobertura", msg_g, "⚡")
                        st.rerun()
                    else:
                        st.error(msg_g)

                if permisos.get("usuarios_permisos", False):
                    if gp2.button("📍 Editar garita / GPS en Administración", key="ops_btn_go_adm_garitas", use_container_width=True):
                        st.session_state["modulo_key"] = "usuarios_permisos"
                        st.rerun()

                with st.container(border=True):
                    _mostrar_aviso_form("form_ops_cobertura")
                    st.caption(
                        f"🏢 **Cliente:** {puesto_edit_obj['empresa_nombre']} · "
                        f"📍 **Ubicación:** {puesto_edit_obj['localidad']} ({puesto_edit_obj.get('direccion') or 'Sin dirección'}) · "
                        f"📞 **Contacto:** {puesto_edit_obj.get('contacto_nombre') or '—'} ({puesto_edit_obj.get('contacto_telefono') or '—'})"
                    )

                    cob_keys = list(COBERTURAS_SERVICIO.keys())
                    cur_cob_k = puesto_edit_obj.get("tipo_cobertura") if puesto_edit_obj.get("tipo_cobertura") in cob_keys else "24H_2X12"
                    f_tcob = st.selectbox(
                        "Esquema de cobertura *",
                        cob_keys,
                        index=cob_keys.index(cur_cob_k),
                        format_func=lambda k: COBERTURAS_SERVICIO[k]["label"],
                        key=f"ops_cob_sel_{puesto_edit_id}",
                    )
                    if f_tcob != "PERSONALIZADO":
                        st.caption(f"🕒 **Horario automático asignado:** `{COBERTURAS_SERVICIO[f_tcob]['horario_texto']}`")

                    _r_ops_cob = _form_rev("form_ops_cobertura")
                    with st.form(f"form_ops_cobertura_{puesto_edit_id}_{_r_ops_cob}"):
                        if f_tcob == "PERSONALIZADO":
                            f_hor_txt = st.text_input(
                                "Horario personalizado *",
                                value=str(puesto_edit_obj.get("horario_contratado") or ""),
                                placeholder="Ej. 07:00–19:00 (Lunes a Sábado)",
                            )
                        else:
                            f_hor_txt = COBERTURAS_SERVICIO[f_tcob]["horario_texto"]

                        sup_ids_f = [None] + [int(u["id"]) for u in supervisores_ops]
                        sup_map_f = {int(u["id"]): f"{u['nombre_completo']} ({u['rol']})" for u in supervisores_ops}
                        cur_sup_id = int(puesto_edit_obj["supervisor_usuario_id"]) if pd.notna(puesto_edit_obj.get("supervisor_usuario_id")) else None
                        idx_sup_f = sup_ids_f.index(cur_sup_id) if cur_sup_id in sup_ids_f else (1 if len(sup_ids_f) > 1 else 0)
                        idx_es = ESTADOS_SERVICIO_OPS.index(puesto_edit_obj["estado_servicio"]) if puesto_edit_obj.get("estado_servicio") in ESTADOS_SERVICIO_OPS else 0

                        oc1, oc2, oc3 = st.columns([0.85, 1.35, 0.9])
                        f_vreq = oc1.number_input(
                            "Vig. por turno *",
                            min_value=1,
                            max_value=25,
                            value=int(puesto_edit_obj.get("vigilantes_requeridos") or 1),
                            step=1,
                        )
                        f_sup_id = oc2.selectbox(
                            "Supervisor responsable",
                            sup_ids_f,
                            index=idx_sup_f,
                            format_func=lambda x: "Sin asignar" if x is None else sup_map_f.get(x, f"ID {x}"),
                        )
                        f_est_s = oc3.selectbox("Estado operativo", ESTADOS_SERVICIO_OPS, index=idx_es)

                        f_cond = st.text_area(
                            "Consignas y condiciones particulares del servicio (protocolos, rondas, dotación)",
                            value=str(puesto_edit_obj.get("condiciones_particulares") or ""),
                            placeholder="Ej. Control de acceso vehicular, rondas cada 2 h, chaleco reflectante, entrega de llaves al encargado...",
                            height=90,
                        )

                        if st.form_submit_button("💾 Guardar Cobertura y Consignas", type="primary", use_container_width=True):
                            ok_op, msg_op = actualizar_cobertura_operativa_puesto(
                                puesto_id=int(puesto_edit_id),
                                tipo_cobertura=f_tcob,
                                horario_contratado=f_hor_txt,
                                vigilantes_requeridos=int(f_vreq),
                                supervisor_usuario_id=f_sup_id,
                                estado_servicio=f_est_s,
                                condiciones_particulares=f_cond,
                            )
                            if ok_op:
                                _reset_form_y_avisar("form_ops_cobertura", msg_op)
                                st.rerun()
                            else:
                                st.error(msg_op)

    # ==========================================================================
    # SUBVISTA 3: RADAR DE COBERTURA, HUECOS, SUSTITUCIONES Y HORAS ADICIONALES
    # ==========================================================================
    elif ops_subvista == "radar":
        st.subheader("1. ⬜ Espacios Sin Cubrir en la Semana Seleccionada")
        if not eval_ops["huecos"]:
            st.success("✅ No hay espacios vacantes sin cubrir en los puestos filtrados para esta semana.")
        else:
            df_h = pd.DataFrame(eval_ops["huecos"])
            df_h["Día"] = df_h["fecha"].apply(lambda d: f"{DIAS_LARGO_ES[d.weekday()]} {d.strftime('%d/%m/%Y')}")
            df_h["Franja"] = df_h["hora_inicio"] + " – " + df_h["hora_fin"]
            df_h["Turno"] = df_h["tipo_turno"].map({"NOCTURNO": "🟣 Nocturno", "DIURNO": "🟢 Diurno"}).fillna("🟢 Diurno")
            st.dataframe(
                df_h[["Día", "localidad", "empresa_nombre", "puesto_nombre", "Franja", "Turno", "detalle"]].rename(
                    columns={"localidad": "Localidad", "empresa_nombre": "Cliente", "puesto_nombre": "Puesto", "detalle": "Diagnóstico"}
                ),
                use_container_width=True,
                hide_index=True,
            )

        st.subheader("2. 🟡 Servicios que Necesitan Sustitución de Personal")
        if not eval_ops["sustituciones"]:
            st.success("✅ Ningún turno asignado está afectado por vacaciones, permisos médicos o bajas en esta semana.")
        else:
            for idx_s, s_blk in enumerate(eval_ops["sustituciones"]):
                with st.container(border=True):
                    rs1, rs2 = st.columns([2.2, 1.4], vertical_alignment="center")
                    rs1.markdown(
                        f"🟡 **{s_blk['puesto_nombre']}** ({s_blk['empresa_nombre']}) · "
                        f"**{DIAS_LARGO_ES[s_blk['fecha'].weekday()]} {s_blk['fecha'].strftime('%d/%m/%Y')}** · "
                        f"`{s_blk['hora_inicio']}–{s_blk['hora_fin']}`\n\n"
                        f"Titular: **{s_blk['empleado_nombre']}** — *{s_blk['detalle']}*"
                    )
                    if puede_editar_ops:
                        disp_s = listar_vigilantes_disponibles_para_fecha(
                            empleados_df, permisos_ops_df, turnos_ops_df, s_blk["fecha"], excluir_emp_id=s_blk["empleado_id"]
                        )
                        if disp_s.empty:
                            rs2.warning("Sin personal libre disponible.")
                        else:
                            e_sust_id = rs2.selectbox(
                                "Reemplazar con",
                                disp_s["id"].tolist(),
                                format_func=lambda eid: f"{disp_s.loc[disp_s['id'] == eid, 'nombre'].values[0]} ({disp_s.loc[disp_s['id'] == eid, 'disponibilidad_tag'].values[0]})",
                                key=f"rad_sust_sel_{idx_s}_{s_blk['uid']}",
                            )
                            if rs2.button("🔄 Aplicar sustitución", key=f"rad_sust_btn_{idx_s}_{s_blk['uid']}", type="primary", use_container_width=True):
                                ok_rs, msg_rs = asignar_o_sustituir_turno_operacion(
                                    turno_id=s_blk["turno_id"],
                                    puesto_id=int(s_blk["puesto_id"]),
                                    nuevo_empleado_id=int(e_sust_id),
                                    fecha_objetivo=s_blk["fecha"],
                                    hora_inicio=s_blk["hora_inicio"],
                                    hora_fin=s_blk["hora_fin"],
                                    solo_ese_dia=True,
                                    nota=f"Sustitución por {s_blk['detalle']}",
                                    creado_por=usuario_actual["username"],
                                    tolerancia_min=tolerancia_ausencia_min,
                                )
                                if ok_rs:
                                    st.success(msg_rs)
                                    st.rerun()
                                else:
                                    st.error(msg_rs)

        c_rad1, c_rad2 = st.columns(2)
        with c_rad1:
            st.subheader("3. 🔴 Empleados que No Han Llegado")
            if not eval_ops["no_llegaron"]:
                st.success("✅ Sin alertas activas de llegada pendiente.")
            else:
                for nl in eval_ops["no_llegaron"]:
                    with st.container(border=True):
                        st.markdown(
                            f"🚨 **{nl['empleado_nombre']}** · **{nl['puesto_nombre']}**\n\n"
                            f"Fecha: `{nl['fecha'].strftime('%d/%m/%Y')}` · Horario: `{nl['hora_inicio']}–{nl['hora_fin']}`"
                        )
                        if nl.get("empleado_telefono"):
                            wa_nl = f"Hola {nl['empleado_nombre']}, tu turno de las {nl['hora_inicio']} en {nl['puesto_nombre']} figura sin ponche. Por favor reporta tu estado."
                            st.link_button("📲 Contactar WhatsApp", construir_url_whatsapp_directo(nl["empleado_telefono"], wa_nl), use_container_width=True)

        with c_rad2:
            st.subheader("4. ⚡ Empleados en Horas Adicionales")
            if not eval_ops["extras"]:
                st.info("No se registran turnos con horas adicionales en esta semana.")
            else:
                df_ex = pd.DataFrame(eval_ops["extras"])
                df_ex["Día"] = df_ex["fecha"].apply(lambda d: d.strftime("%d/%m/%Y"))
                st.dataframe(
                    df_ex[["Día", "empleado_nombre", "puesto_nombre", "hora_inicio", "hora_fin", "horas_extra"]].rename(
                        columns={
                            "empleado_nombre": "Vigilante",
                            "puesto_nombre": "Puesto",
                            "hora_inicio": "Entrada",
                            "hora_fin": "Salida",
                            "horas_extra": "H. Extra",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )


elif modulo_key == "monitor_garitas":
    col_t, col_r = st.columns([5, 1])
    col_t.title("🖥️ Monitor de Garitas en Vivo")
    if col_r.button("🔄 Actualizar", use_container_width=True):
        st.rerun()

    localidades = ["Todas"] + sorted(set(puestos_df["localidad"].dropna().tolist()) | set(localidades_df["nombre"].dropna().tolist()))
    zona_default = usuario_actual["localidad_asignada"]
    idx_def = localidades.index(zona_default) if zona_default in localidades else 0

    c_sel1, c_sel2 = st.columns([1.3, 1.7])
    loc_filtro = c_sel1.selectbox("📍 Seleccionar localidad", localidades, index=idx_def)

    puestos_loc = puestos_df if loc_filtro == "Todas" else puestos_df[puestos_df["localidad"] == loc_filtro]
    puesto_opciones = ["Todos los puestos"] + sorted(puestos_loc["nombre"].dropna().unique().tolist())
    puesto_filtro = c_sel2.selectbox("🛡️ Filtrar por puesto / garita en esa localidad", puesto_opciones)

    df_mon = fichajes_df.copy()
    if loc_filtro != "Todas":
        df_mon = df_mon[df_mon["localidad"] == loc_filtro]
    if puesto_filtro != "Todos los puestos":
        df_mon = df_mon[df_mon["puesto"] == puesto_filtro]

    abiertos = df_mon[df_mon["estado"] == "ABIERTO"].copy()
    via_rfid = df_mon[df_mon["origen_marcaje"] == "HARDWARE_RFID"]
    via_4g = df_mon[df_mon["modo_red"].isin(["4G_AUTONOMO", "OFFLINE_SYNC"])]
    fuera_geo = df_mon[df_mon["en_geocerca"] == 0]

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Vigilantes Presentes Ahora", len(abiertos))
    k2.metric("Marcajes con Token / RFID", len(via_rfid))
    k3.metric("Vía 4G / Offline Sync", len(via_4g))
    k4.metric("Fuera de Geocerca", len(fuera_geo))

    etiqueta_zona = f"{loc_filtro} — {puesto_filtro}" if puesto_filtro != "Todos los puestos" else loc_filtro
    st.subheader(f"🟢 Quién está realmente en servicio ahora ({etiqueta_zona})")

    if abiertos.empty:
        st.info(
            f"No hay vigilantes con turno abierto en **{etiqueta_zona}** en este momento. "
            "Cuando un vigilante pase su token/tarjeta por el lector de la garita o marque entrada, aparecerá aquí con su verificación."
        )
    else:
        ahora_dt = datetime.now()
        cols_cards = st.columns(min(3, len(abiertos)))
        for idx_c, (_, r_ab) in enumerate(abiertos.iterrows()):
            horas_curso = round(max(0.0, (ahora_dt - datetime.fromisoformat(r_ab["entrada"])).total_seconds() / 3600.0), 2)
            token_txt = r_ab["token_rfid"] if r_ab.get("token_rfid") else "Sin token RFID"
            disp_txt = r_ab["dispositivo_id"] if r_ab.get("dispositivo_id") else "App Móvil"
            geo_txt = "Dentro geocerca" if int(r_ab["en_geocerca"]) == 1 else f"Fuera ({r_ab['distancia_m']} m)"
            with cols_cards[idx_c % len(cols_cards)]:
                with st.container(border=True):
                    st.markdown(f"**🦺 {r_ab['empleado']}** (`{r_ab['cod_empleado']}`)")
                    st.caption(f"📍 **{r_ab['localidad']}** · {r_ab['puesto']}")
                    st.markdown(
                        f"- **Token / RFID:** `{token_txt}`\n"
                        f"- **Dispositivo:** `{disp_txt}` (`{r_ab['modo_red']}`)\n"
                        f"- **Hora entrada:** `{r_ab['entrada']}` ({horas_curso} h)\n"
                        f"- **Verificación:** {geo_txt}"
                    )
                    if r_ab.get("foto_entrada") and os.path.exists(r_ab["foto_entrada"]):
                        st.image(r_ab["foto_entrada"], caption="Selfie de acceso", width=120)

        vista_abiertos = abiertos.copy()
        vista_abiertos["horas_en_curso"] = vista_abiertos["entrada"].apply(
            lambda x: round(max(0.0, (ahora_dt - datetime.fromisoformat(x)).total_seconds() / 3600.0), 2)
        )
        st.dataframe(
            vista_abiertos[
                [
                    "cod_empleado", "empleado", "token_rfid", "localidad", "puesto",
                    "entrada", "horas_en_curso", "origen_marcaje", "modo_red", "dispositivo_id",
                ]
            ],
            use_container_width=True, hide_index=True,
        )

    st.subheader(f"🔎 Último marcaje verificado por puesto ({loc_filtro})")
    if not puestos_loc.empty:
        resumen_puestos = []
        for _, p_r in puestos_loc.iterrows():
            f_p = fichajes_df[fichajes_df["puesto_id"] == p_r["id"]]
            if not f_p.empty:
                ult = f_p.iloc[0]
                resumen_puestos.append(
                    {
                        "Localidad": p_r["localidad"],
                        "Puesto / Garita": p_r["nombre"],
                        "Estado Actual": "🟢 EN TURNO" if ult["estado"] == "ABIERTO" else "⚪ Cerrado",
                        "Último Vigilante": ult["empleado"],
                        "Token / RFID": (str(ult.get("token_rfid")) if pd.notna(ult.get("token_rfid")) and str(ult.get("token_rfid")).strip() else "—"),
                        "Dispositivo": (str(ult.get("dispositivo_id")) if pd.notna(ult.get("dispositivo_id")) and str(ult.get("dispositivo_id")).strip() else str(ult.get("origen_marcaje") or "—")),
                        "Última Marca": ult["salida"] if ult["estado"] == "CERRADO" and ult["salida"] else ult["entrada"],
                    }
                )
            else:
                resumen_puestos.append(
                    {
                        "Localidad": p_r["localidad"],
                        "Puesto / Garita": p_r["nombre"],
                        "Estado Actual": "⚪ Sin registros",
                        "Último Vigilante": "—",
                        "Token / RFID": "—",
                        "Dispositivo": "—",
                        "Última Marca": "—",
                    }
                )
        st.dataframe(pd.DataFrame(resumen_puestos), use_container_width=True, hide_index=True)

    st.subheader("📡 Últimos registros recibidos automáticamente desde las garitas")
    st.dataframe(
        df_mon.head(25)[
            [
                "id", "estado", "empleado", "token_rfid", "localidad", "puesto",
                "entrada", "salida", "origen_marcaje", "modo_red", "dispositivo_id",
                "horas_ordinarias", "horas_extra",
            ]
        ],
        use_container_width=True, hide_index=True,
    )


elif modulo_key == "mi_portal_horas":
    st.title("💰 Mis Horas y Cobro Estimado")
    if es_empleado:
        if not emp_id_usuario:
            st.error("Tu usuario no está vinculado a un perfil de vigilante.")
            st.stop()
        emp_ver_id = emp_id_usuario
    else:
        emp_ver_id = st.selectbox(
            "Vista previa como vigilante",
            empleados_df["id"].tolist(),
            format_func=lambda x: (
                f"{empleados_df.loc[empleados_df['id'] == x, 'codigo'].values[0]} — "
                f"{empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}"
            ),
        )

    emp_info = empleados_df.loc[empleados_df["id"] == emp_ver_id].iloc[0]
    mis_fichajes = fichajes_df[fichajes_df["empleado_id"] == emp_ver_id].copy()
    st.info(
        f"**Vigilante:** {emp_info['nombre']} (`{emp_info['codigo']}`) | "
        f"**Tarifa base:** {fmt_mon(emp_info['tarifa_hora_base'])}/h | "
        f"**Jornada diaria:** {jornada_std:.0f} h | "
        f"**Moneda activa:** `{moneda_cod}` | "
        f"**Tarjeta/Token RFID:** `{emp_info['uid_rfid']}`"
    )

    if mis_fichajes.empty:
        st.info("Aún no tienes turnos registrados.")
    else:
        mis_fichajes["fecha_dt"] = pd.to_datetime(mis_fichajes["entrada"])
        f_col1, f_col2 = st.columns(2)
        min_d = mis_fichajes["fecha_dt"].min().date()
        max_d = max(mis_fichajes["fecha_dt"].max().date(), date.today())
        desde = f_col1.date_input("Desde", value=min_d, min_value=min_d, max_value=max_d)
        hasta = f_col2.date_input("Hasta", value=max_d, min_value=min_d, max_value=max_d)
        filtrado = mis_fichajes[
            (mis_fichajes["fecha_dt"].dt.date >= desde) & (mis_fichajes["fecha_dt"].dt.date <= hasta)
        ].copy()
        cerrados_emp = filtrado[filtrado["estado"] == "CERRADO"].copy()
        abiertos_emp = filtrado[filtrado["estado"] == "ABIERTO"]
        if not abiertos_emp.empty:
            st.success(
                f"🟢 Turno activo en **{abiertos_emp.iloc[0]['puesto']}** "
                f"({abiertos_emp.iloc[0]['localidad']}) desde `{abiertos_emp.iloc[0]['entrada']}`."
            )

        h_ord = float(cerrados_emp["horas_ordinarias"].sum())
        h_ext = float(cerrados_emp["horas_extra"].sum())
        h_noc = float(cerrados_emp["horas_nocturnas"].sum())
        p_ord = float(cerrados_emp["pago_ordinario"].sum())
        p_ext = float(cerrados_emp["pago_extra"].sum())
        p_noc = float(cerrados_emp["pago_nocturno"].sum())
        total_cobrar = float(cerrados_emp["coste_laboral"].sum())

        # Columna final más amplia para mostrar el Total a Cobrar completo sin recortes ("...")
        k1, k2, k3, k4, k5 = st.columns([0.9, 1.0, 1.0, 1.0, 1.5])
        k1.metric("Horas Totales", f"{h_ord + h_ext:.1f} h")
        k2.metric("Horas Ordinarias", f"{h_ord:.1f} h", fmt_mon(p_ord))
        k3.metric("Horas Extra", f"{h_ext:.1f} h", f"+{fmt_mon(p_ext)}")
        k4.metric("Horas Nocturnas", f"{h_noc:.1f} h", f"+{fmt_mon(p_noc)}")
        k5.metric("💵 Total a Cobrar", fmt_mon(total_cobrar))

        if not cerrados_emp.empty:
            cerrados_emp = cerrados_emp.sort_values("fecha_dt").reset_index(drop=True)
            cerrados_emp["dia"] = cerrados_emp["fecha_dt"].dt.strftime("%Y-%m-%d")
            cerrados_emp["dia_lbl"] = cerrados_emp["fecha_dt"].apply(formatear_fecha_corta_es)
            cerrados_emp["cobro_dia_num"] = cerrados_emp["coste_laboral"].apply(conv)
            cerrados_emp["base_dia_num"] = cerrados_emp["pago_ordinario"].apply(conv)
            cerrados_emp["extra_dia_num"] = cerrados_emp["pago_extra"].apply(conv)
            cerrados_emp["noche_dia_num"] = cerrados_emp["pago_nocturno"].apply(conv)
            cerrados_emp["horas_dia"] = cerrados_emp["horas_ordinarias"] + cerrados_emp["horas_extra"]

            st.subheader("📊 Tu Cobro Explicado de Forma Sencilla")
            tipo_graf = st.radio(
                "Elige cómo ver el gráfico:",
                [
                    "Cobro por Día (Fácil)",
                    "De dónde sale mi dinero (Base, Extra y Noche)",
                    "Evolución por Jornada (Cortes de Turno)",
                ],
                horizontal=True,
                key="modo_graf_empleado",
            )

            # Ancho estilizado de barras según número de días para evitar bloques exagerados
            dias_unicos = cerrados_emp["dia_lbl"].unique().tolist()
            n_dias = len(dias_unicos)
            ancho_barra = 0.36 if n_dias == 1 else (0.46 if n_dias == 2 else (0.56 if n_dias <= 4 else None))

            if tipo_graf == "Cobro por Día (Fácil)":
                df_dia = (
                    cerrados_emp.groupby(["dia", "dia_lbl", "localidad"], as_index=False)
                    .agg(
                        cobro_dia_num=("cobro_dia_num", "sum"),
                        horas_dia=("horas_dia", "sum"),
                        base_dia_num=("base_dia_num", "sum"),
                        extra_dia_num=("extra_dia_num", "sum"),
                        noche_dia_num=("noche_dia_num", "sum"),
                        puesto=("puesto", lambda s: ", ".join(pd.unique(s))),
                    )
                    .sort_values("dia")
                )

                paleta_locs = ["#0062b8", "#0ea5e9", "#f59e0b", "#10b981", "#6366f1"]
                fig_emp = go.Figure()
                for idx_l, loc_nom in enumerate(df_dia["localidad"].unique()):
                    sub_l = df_dia[df_dia["localidad"] == loc_nom]
                    bar_kwargs = dict(
                        name=str(loc_nom),
                        x=sub_l["dia_lbl"],
                        y=sub_l["cobro_dia_num"],
                        text=[f"<b>{v:,.2f} {moneda_sim}</b>" for v in sub_l["cobro_dia_num"]],
                        textposition="outside",
                        textfont=dict(color="#0f172a", size=14),
                        marker=dict(
                            color=paleta_locs[idx_l % len(paleta_locs)],
                            line=dict(color="#003f7d", width=1.2),
                        ),
                        customdata=sub_l[["horas_dia", "base_dia_num", "extra_dia_num", "noche_dia_num", "puesto"]].values,
                        hovertemplate=(
                            "<b>%{x}</b><br>"
                            "Puesto: %{customdata[4]}<br>"
                            "Horas trabajadas: <b>%{customdata[0]:.1f} h</b><br>"
                            f"Cobro total: <b>%{{y:,.2f}} {moneda_sim}</b><br>"
                            f"Base: %{{customdata[1]:,.2f}} {moneda_sim} · "
                            f"Extra: %{{customdata[2]:,.2f}} {moneda_sim} · "
                            f"Noche: %{{customdata[3]:,.2f}} {moneda_sim}<extra></extra>"
                        ),
                    )
                    if ancho_barra is not None:
                        bar_kwargs["width"] = ancho_barra
                    fig_emp.add_trace(go.Bar(**bar_kwargs))

                max_y = max(1.0, float(df_dia["cobro_dia_num"].max()) * 1.24)
                estilizar_grafica_personal(
                    fig_emp,
                    titulo=f"¿Cuánto vas a cobrar cada día? ({moneda_cod})",
                    titulo_x="Día trabajado",
                    titulo_y=f"Dinero a cobrar ({moneda_sim})",
                    n_categorias=n_dias,
                    con_barras=True,
                )
                fig_emp.update_layout(yaxis_range=[0, max_y])
                st.plotly_chart(fig_emp, use_container_width=True)

            elif tipo_graf == "De dónde sale mi dinero (Base, Extra y Noche)":
                df_partes = (
                    cerrados_emp.groupby(["dia", "dia_lbl"], as_index=False)
                    .agg(
                        base_dia_num=("base_dia_num", "sum"),
                        extra_dia_num=("extra_dia_num", "sum"),
                        noche_dia_num=("noche_dia_num", "sum"),
                        h_ord_dia=("horas_ordinarias", "sum"),
                        h_ext_dia=("horas_extra", "sum"),
                        h_noc_dia=("horas_nocturnas", "sum"),
                        horas_tot=("horas_dia", "sum"),
                        cobro_tot=("cobro_dia_num", "sum"),
                    )
                    .sort_values("dia")
                )

                fig_emp = go.Figure()
                bloques = [
                    ("Horas normales", "base_dia_num", "h_ord_dia", "#005fa3", "#ffffff"),
                    ("Horas extra", "extra_dia_num", "h_ext_dia", "#38bdf8", "#0f172a"),
                    ("Plus de noche", "noche_dia_num", "h_noc_dia", "#f59e0b", "#0f172a"),
                ]
                for nombre_b, col_m, col_h, color_b, txt_color in bloques:
                    textos_b = [
                        f"<b>{m:,.2f} {moneda_sim}</b> ({h:.1f} h)" if m > 0 else ""
                        for m, h in zip(df_partes[col_m], df_partes[col_h])
                    ]
                    bar_kwargs = dict(
                        name=nombre_b,
                        x=df_partes["dia_lbl"],
                        y=df_partes[col_m],
                        text=textos_b,
                        textposition="inside",
                        insidetextanchor="middle",
                        textfont=dict(color=txt_color, size=12),
                        marker=dict(color=color_b, line=dict(color="#ffffff", width=1.0)),
                        customdata=df_partes[[col_h]].values,
                        hovertemplate=(
                            f"<b>{nombre_b}</b> — %{{x}}<br>"
                            f"Importe: <b>%{{y:,.2f}} {moneda_sim}</b><br>"
                            "Horas en este concepto: <b>%{customdata[0]:.1f} h</b><extra></extra>"
                        ),
                    )
                    if ancho_barra is not None:
                        bar_kwargs["width"] = ancho_barra
                    fig_emp.add_trace(go.Bar(**bar_kwargs))

                # Segundo eje Y derecho: horas trabajadas en cada jornada
                fig_emp.add_trace(
                    go.Scatter(
                        name="Horas trabajadas (eje der.)",
                        x=df_partes["dia_lbl"],
                        y=df_partes["horas_tot"],
                        yaxis="y2",
                        mode="markers+text" if n_dias == 1 else "lines+markers+text",
                        text=[f"<b>{h:.1f} h</b>" for h in df_partes["horas_tot"]],
                        textposition="top center",
                        textfont=dict(color="#0f172a", size=13),
                        line=dict(color="#0f172a", width=2.2, dash="dot"),
                        marker=dict(size=11, color="#ffffff", line=dict(color="#0f172a", width=2.5), symbol="diamond"),
                        hovertemplate="<b>%{x}</b><br>Total trabajado: <b>%{y:.1f} h</b><extra></extra>",
                    )
                )

                max_m = max(1.0, float(df_partes["cobro_tot"].max()) * 1.26)
                max_h = max(jornada_std + 2.0, float(df_partes["horas_tot"].max()) * 1.32)
                estilizar_grafica_personal(
                    fig_emp,
                    titulo=f"¿De qué partes sale tu cobro y cuántas horas incluye? ({moneda_cod})",
                    titulo_x="Día trabajado",
                    titulo_y=f"Importe ({moneda_sim})",
                    n_categorias=n_dias,
                    con_barras=True,
                    titulo_y2="Horas trabajadas (h)",
                )
                fig_emp.update_layout(barmode="stack")
                fig_emp.update_layout(yaxis_range=[0, max_m], yaxis2_range=[0, max_h])
                st.plotly_chart(fig_emp, use_container_width=True)

            else:
                # Evolución por cada jornada/turno cerrado con cortes de turno y referencia a jornada de 12 h
                df_ev = cerrados_emp.sort_values("fecha_dt").reset_index(drop=True)
                conteo_dia = {}
                etiquetas_jornada = []
                for _, r_j in df_ev.iterrows():
                    d_l = r_j["dia_lbl"]
                    conteo_dia[d_l] = conteo_dia.get(d_l, 0) + 1
                    etiquetas_jornada.append(
                        f"{d_l}" if (df_ev["dia_lbl"] == d_l).sum() == 1 else f"{d_l} (T{conteo_dia[d_l]})"
                    )
                df_ev["jornada_lbl"] = etiquetas_jornada
                df_ev["tiene_adicional"] = (df_ev["horas_dia"] > jornada_std) | (df_ev["horas_extra"] > 0)
                df_ev["horas_adicionales"] = df_ev.apply(
                    lambda r: round(max(float(r["horas_extra"]), max(0.0, float(r["horas_dia"]) - jornada_std)), 1),
                    axis=1,
                )

                colores_pto = ["#d97706" if ext else "#005fa3" for ext in df_ev["tiene_adicional"]]
                textos_pto = [
                    (
                        f"<b>{m:,.2f} {moneda_sim}</b><br>({h:.1f} h · +{ex:.1f} h extra)"
                        if flag and ex > 0
                        else f"<b>{m:,.2f} {moneda_sim}</b><br>({h:.1f} h)"
                    )
                    for m, h, flag, ex in zip(
                        df_ev["cobro_dia_num"], df_ev["horas_dia"], df_ev["tiene_adicional"], df_ev["horas_adicionales"]
                    )
                ]

                fig_emp = go.Figure()
                fig_emp.add_trace(
                    go.Scatter(
                        name=f"Cobro por jornada ({moneda_sim})",
                        x=df_ev["jornada_lbl"],
                        y=df_ev["cobro_dia_num"],
                        mode="markers+text" if len(df_ev) == 1 else "lines+markers+text",
                        text=textos_pto,
                        textposition="top center",
                        textfont=dict(color="#0f172a", size=12),
                        line=dict(color="#0062b8", width=3),
                        marker=dict(size=13, color=colores_pto, line=dict(color="#ffffff", width=2)),
                        customdata=df_ev[["horas_dia", "horas_adicionales", "puesto", "localidad"]].values,
                        hovertemplate=(
                            "<b>Corte de jornada: %{x}</b><br>"
                            "Puesto: %{customdata[2]} (%{customdata[3]})<br>"
                            f"Cobro turno: <b>%{{y:,.2f}} {moneda_sim}</b><br>"
                            "Duración: <b>%{customdata[0]:.1f} h</b> "
                            "(Adicionales: %{customdata[1]:.1f} h)<extra></extra>"
                        ),
                    )
                )

                # Traza en eje derecho para horas por corte de jornada y línea de jornada estándar (12 h)
                fig_emp.add_trace(
                    go.Scatter(
                        name="Horas de la jornada (eje der.)",
                        x=df_ev["jornada_lbl"],
                        y=df_ev["horas_dia"],
                        yaxis="y2",
                        mode="lines+markers",
                        line=dict(color="#475569", width=2, dash="dash"),
                        marker=dict(size=9, color="#0f172a", symbol="square"),
                        hovertemplate="<b>%{x}</b><br>Horas realizadas: <b>%{y:.1f} h</b><extra></extra>",
                    )
                )
                fig_emp.add_trace(
                    go.Scatter(
                        name=f"Jornada estándar ({jornada_std:.0f} h)",
                        x=df_ev["jornada_lbl"],
                        y=[jornada_std] * len(df_ev),
                        yaxis="y2",
                        mode="lines",
                        line=dict(color="#dc2626", width=1.8, dash="dot"),
                        hoverinfo="skip",
                    )
                )

                # Líneas verticales sutiles de corte en cada jornada realizada
                for idx_j in range(len(df_ev)):
                    fig_emp.add_vline(
                        x=idx_j,
                        line_width=1.2,
                        line_dash="dot",
                        line_color="#94a3b8",
                        opacity=0.65,
                    )

                max_m_ev = max(1.0, float(df_ev["cobro_dia_num"].max()) * 1.32)
                max_h_ev = max(jornada_std + 4.0, float(df_ev["horas_dia"].max()) * 1.35)
                estilizar_grafica_personal(
                    fig_emp,
                    titulo=f"Cortes por Jornada Realizada y Horas Adicionales ({moneda_cod})",
                    titulo_x="Jornada / Fecha de turno",
                    titulo_y=f"Dinero a cobrar ({moneda_sim})",
                    n_categorias=len(df_ev),
                    con_barras=False,
                    titulo_y2="Horas por jornada (h)",
                )
                fig_emp.update_layout(yaxis_range=[0, max_m_ev], yaxis2_range=[0, max_h_ev])
                st.plotly_chart(fig_emp, use_container_width=True)
                st.caption(
                    f"🔵 Punto azul: jornada dentro de las {jornada_std:.0f} h estándar · "
                    f"🟠 Punto naranja: jornada con horas adicionales / extra · "
                    f"Línea punteada roja (eje derecho): referencia de jornada de {jornada_std:.0f} h."
                )

            st.subheader("📋 Detalle de Jornadas Trabajadas")
            st.markdown(
                "<p style='text-align:center; color:#475569; margin-top:-0.55rem; margin-bottom:0.8rem; font-size:0.9rem;'>"
                "Desglose por día, localidad, puesto e importe correspondiente</p>",
                unsafe_allow_html=True,
            )
            tabla_emp = cerrados_emp.copy()
            tabla_emp["Pago Base"] = tabla_emp["pago_ordinario"].apply(fmt_mon)
            tabla_emp["Pago Extra"] = tabla_emp["pago_extra"].apply(fmt_mon)
            tabla_emp["Plus Noche"] = tabla_emp["pago_nocturno"].apply(fmt_mon)
            tabla_emp["Total Día"] = tabla_emp["coste_laboral"].apply(fmt_mon)
            tabla_emp_vista = tabla_emp[
                [
                    "dia_lbl", "localidad", "puesto", "empresa_cliente", "entrada", "salida",
                    "origen_marcaje", "horas_ordinarias", "horas_extra", "horas_nocturnas",
                    "Pago Base", "Pago Extra", "Plus Noche", "Total Día",
                ]
            ].rename(
                columns={
                    "dia_lbl": "Día", "localidad": "Localidad", "puesto": "Puesto",
                    "empresa_cliente": "Empresa", "entrada": "Entrada", "salida": "Salida",
                    "origen_marcaje": "Método", "horas_ordinarias": "H. Ord.",
                    "horas_extra": "H. Extra", "horas_nocturnas": "H. Noct.",
                }
            )
            st.dataframe(tabla_emp_vista, use_container_width=True, hide_index=True)

    # --------------------------------------------------------------------------
    # COMPROBANTES DE PAGO (PDF) Y ANTICIPOS / PRÉSTAMOS DEL VIGILANTE
    # --------------------------------------------------------------------------
    st.divider()
    st.subheader("🧾 Mis Comprobantes de Pago (PDF)")
    mis_comp_df = cargar_nomina_detalle(empleado_id=emp_ver_id)
    if mis_comp_df.empty:
        st.info("Cuando Finanzas cierre una nómina definitiva, aquí podrás consultar y descargar tus comprobantes oficiales en PDF.")
    else:
        for _, cr in mis_comp_df.head(12).iterrows():
            mon_c = str(cr.get("moneda_codigo") or moneda_cod)
            sim_c = MONEDAS_DISPONIBLES.get(mon_c, MONEDAS_DISPONIBLES["EUR"])["simbolo"]
            tasa_c = float(cr.get("tasa_aplicada") or moneda_tasa)
            def _mc(v_eur, _t=tasa_c):
                return round(float(v_eur or 0.0) * _t, 2)
            with st.container(border=True):
                cc1, cc2, cc3 = st.columns([2.2, 1.3, 1.0], vertical_alignment="center")
                cc1.markdown(
                    f"**📄 {cr['periodo_nombre']}** · `{cr['codigo_nomina']}` ({cr['frecuencia']})<br>"
                    f"<small style='color:#64748b;'>Días: {int(cr['dias_trabajados'])} · "
                    f"Devengado: {_mc(cr['total_devengado']):,.2f} {sim_c} · "
                    f"Deducciones: -{_mc(cr['total_deducciones']):,.2f} {sim_c}</small>",
                    unsafe_allow_html=True,
                )
                cc2.markdown(
                    f"<div style='text-align:right; font-size:1.05rem; font-weight:800; color:#15803d;'>"
                    f"Neto: {_mc(cr['salario_neto']):,.2f} {sim_c}</div>",
                    unsafe_allow_html=True,
                )
                saldo_emp_act = saldo_pendiente_anticipos_empleado(emp_ver_id)
                pdf_comp_v = generar_comprobante_pago_pdf_bytes(
                    codigo_nomina=str(cr["codigo_nomina"]),
                    periodo_nombre=str(cr["periodo_nombre"]),
                    fecha_emision=str(cr.get("fecha_cierre") or date.today().isoformat())[:10],
                    empresa_emisora="SERVIP SECURITY",
                    empleado_codigo=str(cr["codigo_empleado"]),
                    empleado_nombre=str(cr["nombre_empleado"]),
                    empleado_cedula=str(cr.get("cedula_empleado") or ""),
                    empleado_cargo=str(cr.get("cargo_empleado") or "Vigilante de Seguridad"),
                    banco_nombre=str(cr.get("banco_snapshot") or ""),
                    cuenta_bancaria=str(cr.get("cuenta_snapshot") or ""),
                    dias_trabajados=int(cr["dias_trabajados"]),
                    horas_ordinarias=float(cr["horas_ordinarias"]),
                    horas_extra=float(cr["horas_extra"]),
                    horas_nocturnas=float(cr["horas_nocturnas"]),
                    sueldo_base=_mc(cr["sueldo_base"]),
                    pago_horas_extra=_mc(cr["pago_horas_extra"]),
                    recargo_nocturno=_mc(cr["recargo_nocturno"]),
                    bonificaciones=_mc(cr["bonificaciones"]),
                    total_devengado=_mc(cr["total_devengado"]),
                    deduccion_ss_afp=_mc(cr["deduccion_ss_afp"]),
                    deduccion_salud_sfs=_mc(cr["deduccion_salud_sfs"]),
                    deduccion_isr_irpf=_mc(cr["deduccion_isr_irpf"]),
                    otras_deducciones_legales=_mc(cr["otras_deducciones_legales"]),
                    descuentos_autorizados=_mc(cr["descuentos_autorizados"]),
                    descuento_anticipos=_mc(cr["descuento_anticipos"]),
                    descuento_prestamos=_mc(cr["descuento_prestamos"]),
                    total_deducciones=_mc(cr["total_deducciones"]),
                    salario_neto=_mc(cr["salario_neto"]),
                    saldo_pendiente_anticipos=_mc(saldo_emp_act),
                    moneda_simbolo=sim_c,
                    moneda_codigo=mon_c,
                    perfil_legal=str(cr.get("perfil_legal") or cfg_portal["nomina_perfil_legal"]),
                )
                cc3.download_button(
                    "⬇️ Descargar PDF",
                    data=pdf_comp_v,
                    file_name=f"Comprobante_{cr['codigo_nomina']}_{cr['codigo_empleado']}.pdf",
                    mime="application/pdf",
                    key=f"vig_dl_comp_{cr['id']}",
                    use_container_width=True,
                )

    st.subheader("💳 Mis Anticipos y Préstamos")
    mis_ant_df = cargar_anticipos_prestamos(empleado_id=emp_ver_id)
    saldo_vig_eur = saldo_pendiente_anticipos_empleado(emp_ver_id)
    ap_k1, ap_k2, ap_k3 = st.columns(3)
    ap_k1.metric("Saldo Pendiente Actual", fmt_mon(saldo_vig_eur))
    ap_k2.metric(
        "Créditos / Anticipos Activos",
        int((mis_ant_df["estado"] == "APROBADO").sum()) if not mis_ant_df.empty else 0,
    )
    ap_k3.metric(
        "Solicitudes Pendientes de Aprobación",
        int((mis_ant_df["estado"] == "PENDIENTE").sum()) if not mis_ant_df.empty else 0,
    )

    if not mis_ant_df.empty:
        v_ma = mis_ant_df.copy()
        v_ma["Tipo"] = v_ma["tipo"].map({"ANTICIPO": "Anticipo", "PRESTAMO": "Préstamo"}).fillna(v_ma["tipo"])
        v_ma["Monto Total"] = v_ma["monto_total_eur"].apply(fmt_mon)
        v_ma["Cuota / Nómina"] = v_ma["cuota_fija_eur"].apply(fmt_mon)
        v_ma["Pagado"] = v_ma["monto_pagado_eur"].apply(fmt_mon)
        v_ma["Saldo Pendiente"] = v_ma["saldo_pendiente_eur"].apply(fmt_mon)
        v_ma["Estado"] = v_ma["estado"].map({
            "PENDIENTE": "⏳ Pendiente aprobación",
            "APROBADO": "🟢 Activo (en descuento)",
            "SALDADO": "✅ Saldado",
            "RECHAZADO": "❌ Rechazado",
        }).fillna(v_ma["estado"])
        st.dataframe(
            v_ma[["codigo", "Tipo", "Monto Total", "num_cuotas", "Cuota / Nómina", "Pagado", "Saldo Pendiente", "Estado", "motivo"]].rename(
                columns={"codigo": "Código", "num_cuotas": "Cuotas", "motivo": "Motivo"}
            ),
            use_container_width=True,
            hide_index=True,
        )

    with st.expander("➕ Solicitar un Anticipo de Salario o Préstamo (sujeto a aprobación de Finanzas/Admin)", expanded=False):
        _mostrar_aviso_form("form_vig_solicitar_anticipo")
        _r_form_vig_solicitar_anticipo = _form_rev("form_vig_solicitar_anticipo")
        with st.form(f"form_vig_solicitar_anticipo_{_r_form_vig_solicitar_anticipo}"):
            sv1, sv2, sv3 = st.columns([1.0, 1.1, 0.9])
            sv_tipo = sv1.selectbox("Tipo de solicitud *", ["ANTICIPO", "PRESTAMO"], format_func=lambda x: "Anticipo de salario" if x == "ANTICIPO" else "Préstamo personal")
            sv_monto = sv2.number_input(f"Monto solicitado ({moneda_sim}) *", min_value=1.0, max_value=1000000.0, value=max(10.0, round(conv(77.52), 0)), step=10.0)
            sv_cuotas = sv3.number_input("Cuotas propuestas", min_value=1, max_value=24, value=2, step=1)
            sv_mot = st.text_input("Motivo de la solicitud *", placeholder="Ej. Gastos médicos / emergencia familiar...")
            if st.form_submit_button("📤 Enviar Solicitud a Finanzas / Administración", type="primary", use_container_width=True):
                monto_eur_v = round(sv_monto / moneda_tasa, 2)
                ok_sv, msg_sv = crear_anticipo_prestamo(
                    empleado_id=emp_ver_id,
                    tipo=sv_tipo,
                    monto_total_eur=monto_eur_v,
                    num_cuotas=int(sv_cuotas),
                    cuota_fija_eur=round(monto_eur_v / max(1, int(sv_cuotas)), 2),
                    motivo=sv_mot,
                    solicitado_por=usuario_actual["nombre_completo"],
                    aprobar_directo=False,
                )
                if ok_sv:
                    _reset_form_y_avisar("form_vig_solicitar_anticipo", msg_sv)
                    st.rerun()
                else:
                    st.error(msg_sv)


elif modulo_key == "mis_faltas":
    st.title("📋 Mis Faltas Disciplinarias y Avisos")
    mis_f = faltas_df[faltas_df["empleado_id"] == emp_id_usuario].copy() if (es_empleado and emp_id_usuario) else faltas_df.copy()
    if mis_f.empty:
        st.success("No tienes faltas disciplinarias registradas.")
    else:
        fm1, fm2, fm3, fm4 = st.columns([1.15, 1.0, 1.15, 1.25])
        mf_per = fm1.selectbox("Período", OPCIONES_PERIODO_HIST, index=0, key="mf_per")
        mf_grav = fm2.selectbox("Gravedad", ["Todas"] + sorted(mis_f["gravedad"].dropna().unique().tolist()), key="mf_grav")
        mf_tipo = fm3.selectbox("Infracción", ["Todas"] + sorted(mis_f["tipo"].dropna().unique().tolist()), key="mf_tipo")
        mf_q = fm4.text_input("🔍 Buscar", placeholder="Puesto, descripción o acuse...", key="mf_q")

        mf_d1 = mf_d2 = None
        if mf_per == "Rango personalizado":
            cd_mf1, cd_mf2 = st.columns(2)
            mf_d1 = cd_mf1.date_input("Desde", value=date.today() - timedelta(days=30), key="mf_d1")
            mf_d2 = cd_mf2.date_input("Hasta", value=date.today(), min_value=mf_d1, key="mf_d2")

        mis_f_fil = aplicar_filtro_periodo(mis_f, "fecha", mf_per, mf_d1, mf_d2)
        if mf_grav != "Todas":
            mis_f_fil = mis_f_fil[mis_f_fil["gravedad"] == mf_grav]
        if mf_tipo != "Todas":
            mis_f_fil = mis_f_fil[mis_f_fil["tipo"] == mf_tipo]
        if mf_q.strip():
            qm = mf_q.strip().lower()
            mis_f_fil = mis_f_fil[
                mis_f_fil["puesto"].str.lower().str.contains(qm, na=False)
                | mis_f_fil["descripcion"].str.lower().str.contains(qm, na=False)
                | mis_f_fil["tipo"].str.lower().str.contains(qm, na=False)
                | mis_f_fil["codigo_acuse"].fillna("").str.lower().str.contains(qm, na=False)
            ]

        mostrar_mf = st.toggle(f"👁️ Mostrar faltas y avisos ({len(mis_f_fil)} encontrados)", value=True, key="tog_show_mf")
        if mostrar_mf:
            if mis_f_fil.empty:
                st.info("No hay faltas o avisos que coincidan con el filtro aplicado.")
            else:
                mis_f_pag = paginar_df_ui(mis_f_fil, "mis_faltas", opciones=(5, 10, 20, 50), default_idx=1)
                mis_f_pag = mis_f_pag.copy()
                mis_f_pag["Fecha del Hecho"] = mis_f_pag["fecha"].apply(formatear_fecha_hora_legible)
                mis_f_pag["Medida"] = mis_f_pag.get("medida_adoptada", pd.Series("—", index=mis_f_pag.index)).fillna("Pendiente de definir")
                mis_f_pag["Seguimiento"] = mis_f_pag.get("estado_seguimiento", pd.Series("ABIERTA", index=mis_f_pag.index)).fillna("ABIERTA").map(ETIQUETAS_ESTADO_DISC).fillna("🔴 Abierta")
                st.dataframe(
                    mis_f_pag[["Fecha del Hecho", "localidad", "puesto", "tipo", "gravedad", "Medida", "Seguimiento", "descripcion", "codigo_acuse"]].rename(
                        columns={
                            "localidad": "Localidad",
                            "puesto": "Servicio / Puesto",
                            "tipo": "Incidencia / Infracción",
                            "gravedad": "Gravedad",
                            "descripcion": "Descripción",
                            "codigo_acuse": "Acuse",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )


elif modulo_key == "notificaciones_vigilante":
    st.title("🔔 Notificaciones")
    st.caption("Informaciones generales y comunicados operativos enviados por supervisión y administración.")

    df_ng_todas = cargar_notificaciones_generales()
    leidas_set = obtener_ids_notificaciones_leidas(usuario_actual["id"])

    if es_empleado:
        df_visibles = filtrar_notificaciones_para_vigilante(
            df_ng_todas,
            emp_id_usuario,
            usuario_actual.get("localidad_asignada", "Todas"),
        )
    else:
        vista_prev_opc = [None] + empleados_df["id"].tolist()
        vig_prev_id = st.selectbox(
            "Vista previa de notificaciones",
            vista_prev_opc,
            format_func=lambda x: "📋 Ver todas las notificaciones enviadas" if x is None else (
                f"👤 Vista como vigilante: "
                f"{empleados_df.loc[empleados_df['id'] == x, 'codigo'].values[0]} — "
                f"{empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}"
            ),
            key="sel_prev_notif_vig",
        )
        if vig_prev_id is None:
            df_visibles = df_ng_todas.copy()
        else:
            usr_vinc = next((u for u in listar_usuarios() if u.get("empleado_id") == vig_prev_id), None)
            loc_prev = usr_vinc["localidad_asignada"] if usr_vinc else "Todas"
            df_visibles = filtrar_notificaciones_para_vigilante(df_ng_todas, vig_prev_id, loc_prev)

    total_n = len(df_visibles)
    sin_leer_ids = [int(nid) for nid in df_visibles["id"].tolist() if int(nid) not in leidas_set] if not df_visibles.empty else []
    urg_imp_n = int(df_visibles["prioridad"].isin(["Urgente", "Importante"]).sum()) if not df_visibles.empty else 0

    m1, m2, m3 = st.columns(3)
    m1.metric("Total de Notificaciones", total_n)
    m2.metric("Sin Leer", len(sin_leer_ids))
    m3.metric("Importantes / Urgentes", urg_imp_n)

    if df_visibles.empty:
        st.info("No tienes notificaciones generales registradas en este momento.")
    else:
        f1, f2, f3, f4 = st.columns([1.05, 0.95, 0.95, 1.35])
        per_not = f1.selectbox("Período", OPCIONES_PERIODO_HIST, index=0, key="per_notif_vig")
        est_not = f2.selectbox("Lectura", ["Todas", "🆕 Sin leer", "✅ Leídas"], key="est_notif_vig")
        prio_not = f3.selectbox("Prioridad", ["Todas", "Urgente", "Importante", "Informativo"], key="prio_notif_vig")
        q_not = f4.text_input("🔍 Buscar", placeholder="Asunto, mensaje o remitente...", key="q_notif_vig")

        not_d1 = not_d2 = None
        if per_not == "Rango personalizado":
            cn_d1, cn_d2 = st.columns(2)
            not_d1 = cn_d1.date_input("Desde", value=date.today() - timedelta(days=30), key="not_d1")
            not_d2 = cn_d2.date_input("Hasta", value=date.today(), min_value=not_d1, key="not_d2")

        df_fil = aplicar_filtro_periodo(df_visibles, "fecha_envio", per_not, not_d1, not_d2)
        if est_not == "🆕 Sin leer":
            df_fil = df_fil[~df_fil["id"].astype(int).isin(leidas_set)]
        elif est_not == "✅ Leídas":
            df_fil = df_fil[df_fil["id"].astype(int).isin(leidas_set)]
        if prio_not != "Todas":
            df_fil = df_fil[df_fil["prioridad"] == prio_not]
        if q_not.strip():
            ql = q_not.strip().lower()
            df_fil = df_fil[
                df_fil["titulo"].str.lower().str.contains(ql, na=False)
                | df_fil["mensaje"].str.lower().str.contains(ql, na=False)
                | df_fil["remitente_nombre"].str.lower().str.contains(ql, na=False)
            ]

        tb1, tb2, tb3 = st.columns([1.3, 1.1, 1.2], vertical_alignment="center")
        mostrar_not_lista = tb1.toggle(
            f"👁️ Mostrar lista ({len(df_fil)} encontradas)",
            value=True,
            key="tog_show_notif_vig",
        )
        expandir_not_todas = tb2.toggle(
            "📂 Expandir todas",
            value=False,
            key="tog_exp_notif_vig",
            help="Por defecto cada notificación aparece plegada en una línea compacta (excepto nuevas sin leer si activas expandir).",
        )
        if sin_leer_ids:
            if tb3.button("✔️ Marcar todas como leídas", key="btn_leer_todas_not", use_container_width=True):
                marcar_varias_notificaciones_leidas(sin_leer_ids, usuario_actual["id"])
                st.rerun()
        else:
            tb3.caption("✅ Todas tus notificaciones están al día.")

        if mostrar_not_lista:
            if df_fil.empty:
                st.info("No hay notificaciones que coincidan con el filtro aplicado.")
            else:
                df_not_pag = paginar_df_ui(df_fil, "notif_vig", opciones=(5, 10, 20, 50), default_idx=0)
                import html as _html_mod

                for _, nr in df_not_pag.iterrows():
                    nid = int(nr["id"])
                    es_leida = nid in leidas_set
                    prio_v = str(nr.get("prioridad") or "Informativo")
                    cls_prio, ico_prio, sym_prio = {
                        "Urgente": ("notif-urgente", "🔴 Urgente", "🔴"),
                        "Importante": ("notif-importante", "🟠 Importante", "🟠"),
                        "Informativo": ("notif-informativo", "🔵 Informativo", "🔵"),
                    }.get(prio_v, ("notif-informativo", f"🔵 {prio_v}", "🔵"))

                    alc_v = str(nr.get("alcance") or "TODOS").upper()
                    if alc_v == "TODOS":
                        dest_txt = "Todos los vigilantes"
                    elif alc_v == "LOCALIDAD":
                        dest_txt = f"Localidad: {nr.get('localidad_destino') or 'Todas'}"
                    else:
                        dest_txt = f"Directo a: {nr.get('nombre_empleado_destino') or 'Vigilante'}"

                    estado_badge = (
                        "<span class='notif-badge notif-leida'>✅ Leída</span>"
                        if es_leida
                        else "<span class='notif-badge notif-nueva'>🆕 Nueva</span>"
                    )
                    est_corto = "✅ Leída" if es_leida else "🆕 Nueva"
                    fecha_leg = formatear_fecha_hora_legible(nr.get("fecha_envio"))
                    titulo_esc = _html_mod.escape(str(nr["titulo"]))
                    rem_esc = _html_mod.escape(f"{nr['remitente_nombre']} ({nr['remitente_rol']})")
                    dest_esc = _html_mod.escape(dest_txt)
                    msg_esc = _html_mod.escape(str(nr["mensaje"]))

                    resumen_linea = f"{sym_prio} **{nr['titulo']}** · 🗓️ {fecha_leg} · {est_corto}"
                    with st.expander(resumen_linea, expanded=(expandir_not_todas or (not es_leida and len(df_not_pag) <= 3))):
                        st.markdown(
                            f"""
                            <div class="notif-card-header">
                                <div class="notif-title">📌 {titulo_esc}</div>
                                <div>
                                    <span class="notif-badge {cls_prio}">{ico_prio}</span>
                                    {estado_badge}
                                </div>
                            </div>
                            <div class="notif-meta">
                                🗓️ {fecha_leg} &nbsp;·&nbsp; 👤 <b>Enviado por:</b> {rem_esc} &nbsp;·&nbsp; 🎯 {dest_esc}
                            </div>
                            <div class="notif-body">{msg_esc}</div>
                            """,
                            unsafe_allow_html=True,
                        )
                        if not es_leida:
                            c_sp, c_ok = st.columns([3.2, 1.0])
                            if c_ok.button("✔️ Marcar como leída", key=f"btn_leer_not_{nid}", use_container_width=True):
                                marcar_notificacion_leida(nid, usuario_actual["id"])
                                st.rerun()


elif modulo_key == "reportar_incidencia":
    st.title("🚨 Incidencias en Puesto de Trabajo")
    st.caption(
        "Reporta cualquier novedad, incidente o situación ocurrida en tu puesto. "
        "Llegará de inmediato a Supervisión y Administración Interna, y aquí podrás ver cuándo confirmen haberla recibido."
    )

    if es_empleado:
        if not emp_id_usuario:
            st.error("Tu usuario no está vinculado a un perfil de vigilante.")
            st.stop()
        emp_inc_id = emp_id_usuario
    else:
        emp_inc_id = st.selectbox(
            "Vista previa / Reportar como vigilante",
            empleados_df["id"].tolist(),
            format_func=lambda x: (
                f"{empleados_df.loc[empleados_df['id'] == x, 'codigo'].values[0]} — "
                f"{empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}"
            ),
            key="sel_prev_inc_vig",
        )

    emp_inc_row = empleados_df.loc[empleados_df["id"] == emp_inc_id].iloc[0]

    # Detectar el puesto más reciente o turno abierto del vigilante para preseleccionarlo
    fich_emp_inc = fichajes_df[fichajes_df["empleado_id"] == emp_inc_id]
    puestos_ids_all = puestos_df["id"].tolist()
    idx_puesto_def = 0
    if not fich_emp_inc.empty:
        p_rec_id = int(fich_emp_inc.iloc[0]["puesto_id"])
        if p_rec_id in puestos_ids_all:
            idx_puesto_def = puestos_ids_all.index(p_rec_id)

    st.subheader("1. Reportar Nueva Incidencia")
    with st.container(border=True):
        _mostrar_aviso_form("form_reportar_incidencia")
        _r_form_reportar_incidencia = _form_rev("form_reportar_incidencia")
        with st.form(f"form_reportar_incidencia_{_r_form_reportar_incidencia}"):
            ci1, ci2 = st.columns(2)
            inc_puesto_id = ci1.selectbox(
                "Puesto / Garita donde ocurrió *",
                puestos_ids_all,
                index=idx_puesto_def,
                format_func=lambda x: (
                    f"[{puestos_df.loc[puestos_df['id'] == x, 'localidad'].values[0]}] "
                    f"{puestos_df.loc[puestos_df['id'] == x, 'nombre'].values[0]}"
                ),
            )
            inc_cat = ci2.selectbox("Tipo de incidencia *", CATEGORIAS_INCIDENCIA)

            ahora_inc = datetime.now().replace(second=0, microsecond=0)
            ci3, ci4, ci5 = st.columns([1.0, 1.0, 1.1])
            inc_fecha = ci3.date_input("📅 Fecha del suceso", value=ahora_inc.date(), max_value=date.today())
            inc_hora = ci4.time_input("🕒 Hora del suceso", value=ahora_inc.time(), step=timedelta(minutes=5))
            inc_grav = ci5.selectbox("Nivel de gravedad *", ["Baja", "Media", "Alta", "Crítica"], index=1)

            inc_titulo = st.text_input(
                "Asunto / Resumen breve *",
                placeholder="Ej. Puerta de acceso vehicular averiada, visitante sin acreditación...",
            )
            inc_desc = st.text_area(
                "Descripción detallada de la incidencia *",
                placeholder="Describe qué ocurrió, personas o equipos involucrados y medidas tomadas en el momento...",
                height=130,
            )
            inc_archivo = st.file_uploader(
                "Adjuntar foto o evidencia (opcional - JPG, PNG o PDF)",
                type=["jpg", "jpeg", "png", "pdf"],
            )

            if st.form_submit_button("📤 Enviar Incidencia", type="primary", use_container_width=True):
                dt_inc = datetime.combine(inc_fecha, inc_hora).isoformat(timespec="seconds")
                ok_i, msg_i = crear_incidencia_puesto(
                    empleado_id=emp_inc_id,
                    usuario_reporta_id=usuario_actual["id"],
                    puesto_id=inc_puesto_id,
                    fecha_incidencia_iso=dt_inc,
                    categoria=inc_cat,
                    gravedad=inc_grav,
                    titulo=inc_titulo,
                    descripcion=inc_desc,
                    evidencia_bytes=inc_archivo.getvalue() if inc_archivo else None,
                    evidencia_nombre=inc_archivo.name if inc_archivo else "",
                )
                if ok_i:
                    _reset_form_y_avisar("form_reportar_incidencia", msg_i)
                    st.rerun()
                else:
                    st.error(msg_i)

    st.subheader("2. Mis Incidencias Enviadas y Confirmación de Recepción")
    df_inc_all = cargar_incidencias_puesto()
    mis_inc = df_inc_all[df_inc_all["empleado_id"] == emp_inc_id].copy() if not df_inc_all.empty else pd.DataFrame()

    if mis_inc.empty:
        st.info(f"Aún no hay incidencias reportadas por **{emp_inc_row['nombre']}**.")
    else:
        total_mi = len(mis_inc)
        rec_sup_mi = int((mis_inc["recibido_supervisor"] == 1).sum())
        rec_adm_mi = int((mis_inc["recibido_admin_interno"] == 1).sum())
        resueltas_mi = int((mis_inc["estado"] == "RESUELTA").sum())

        km1, km2, km3, km4 = st.columns(4)
        km1.metric("Incidencias Enviadas", total_mi)
        km2.metric("Recibidas por Supervisor", f"{rec_sup_mi} / {total_mi}")
        km3.metric("Recibidas por Admin Interno", f"{rec_adm_mi} / {total_mi}")
        km4.metric("Resueltas", resueltas_mi)

        fi1, fi2, fi3, fi4 = st.columns([1.05, 0.95, 1.15, 1.25])
        mi_per = fi1.selectbox("Período", OPCIONES_PERIODO_HIST, index=0, key="mi_inc_per")
        mi_est = fi2.selectbox("Estado", ["Todos", "ABIERTA", "EN_REVISION", "RESUELTA"], key="mi_inc_est")
        mi_rec = fi3.selectbox(
            "Confirmación",
            ["Todas", "Pendientes de confirmar", "Confirmadas por ambos"],
            key="mi_inc_rec",
        )
        mi_q = fi4.text_input("🔍 Buscar", placeholder="Asunto, puesto o categoría...", key="mi_inc_q")

        mi_d1 = mi_d2 = None
        if mi_per == "Rango personalizado":
            cm_d1, cm_d2 = st.columns(2)
            mi_d1 = cm_d1.date_input("Desde", value=date.today() - timedelta(days=30), key="mi_inc_d1")
            mi_d2 = cm_d2.date_input("Hasta", value=date.today(), min_value=mi_d1, key="mi_inc_d2")

        mis_inc_fil = aplicar_filtro_periodo(mis_inc, "fecha_incidencia", mi_per, mi_d1, mi_d2)
        if mi_est != "Todos":
            mis_inc_fil = mis_inc_fil[mis_inc_fil["estado"] == mi_est]
        if mi_rec == "Pendientes de confirmar":
            mis_inc_fil = mis_inc_fil[
                (mis_inc_fil["recibido_supervisor"] == 0) | (mis_inc_fil["recibido_admin_interno"] == 0)
            ]
        elif mi_rec == "Confirmadas por ambos":
            mis_inc_fil = mis_inc_fil[
                (mis_inc_fil["recibido_supervisor"] == 1) & (mis_inc_fil["recibido_admin_interno"] == 1)
            ]
        if mi_q.strip():
            qmi = mi_q.strip().lower()
            mis_inc_fil = mis_inc_fil[
                mis_inc_fil["titulo"].str.lower().str.contains(qmi, na=False)
                | mis_inc_fil["descripcion"].str.lower().str.contains(qmi, na=False)
                | mis_inc_fil["puesto_nombre"].str.lower().str.contains(qmi, na=False)
                | mis_inc_fil["categoria"].str.lower().str.contains(qmi, na=False)
            ]

        t_mi1, t_mi2 = st.columns([1.4, 1.2], vertical_alignment="center")
        mostrar_mi_inc = t_mi1.toggle(
            f"👁️ Mostrar mis incidencias ({len(mis_inc_fil)} encontradas)",
            value=True,
            key="tog_show_mi_inc",
        )
        expandir_mi_inc = t_mi2.toggle("📂 Expandir todas", value=False, key="tog_exp_mi_inc")

        if mostrar_mi_inc:
            if mis_inc_fil.empty:
                st.info("No hay incidencias que coincidan con el filtro aplicado.")
            else:
                mis_inc_pag = paginar_df_ui(mis_inc_fil, "mi_inc", opciones=(5, 10, 20, 50), default_idx=0)
                import html as _html_inc

                for _, ir in mis_inc_pag.iterrows():
                    iid_v = int(ir["id"])
                    grav_v = str(ir.get("gravedad") or "Media")
                    cls_g, ico_g, sym_g = {
                        "Crítica": ("notif-urgente", "🔴 Crítica", "🔴"),
                        "Alta": ("notif-urgente", "🟠 Alta", "🟠"),
                        "Media": ("notif-importante", "🟡 Media", "🟡"),
                        "Baja": ("notif-informativo", "🔵 Baja", "🔵"),
                    }.get(grav_v, ("notif-informativo", grav_v, "🔵"))

                    est_v = str(ir.get("estado") or "ABIERTA")
                    cls_e, ico_e = {
                        "ABIERTA": ("notif-nueva", "📌 Abierta"),
                        "EN_REVISION": ("notif-importante", "🔎 En Revisión"),
                        "RESUELTA": ("notif-leida", "✅ Resuelta"),
                    }.get(est_v, ("notif-leida", est_v))

                    sup_ok = int(ir["recibido_supervisor"]) == 1
                    adm_ok = int(ir["recibido_admin_interno"]) == 1

                    if sup_ok:
                        sup_badge = (
                            f"<span class='ack-ok'>✅ Recibido por Supervisor: "
                            f"{_html_inc.escape(str(ir.get('supervisor_nombre') or 'Supervisor'))} "
                            f"({formatear_fecha_hora_legible(ir.get('supervisor_fecha'))})</span>"
                        )
                    else:
                        sup_badge = "<span class='ack-pend'>⏳ Pendiente de confirmación por Supervisor</span>"

                    if adm_ok:
                        adm_badge = (
                            f"<span class='ack-ok'>✅ Recibido por Admin Interno: "
                            f"{_html_inc.escape(str(ir.get('admin_interno_nombre') or 'Administración'))} "
                            f"({formatear_fecha_hora_legible(ir.get('admin_interno_fecha'))})</span>"
                        )
                    else:
                        adm_badge = "<span class='ack-pend'>⏳ Pendiente de confirmación por Admin Interno</span>"

                    notas_html = ""
                    if str(ir.get("supervisor_nota") or "").strip():
                        notas_html += (
                            f"<div class='ack-note'><b>🛡️ Respuesta de Supervisión "
                            f"({_html_inc.escape(str(ir.get('supervisor_nombre') or ''))}):</b> "
                            f"{_html_inc.escape(str(ir['supervisor_nota']))}</div>"
                        )
                    if str(ir.get("admin_interno_nota") or "").strip():
                        notas_html += (
                            f"<div class='ack-note'><b>🧭 Respuesta de Administración Interna "
                            f"({_html_inc.escape(str(ir.get('admin_interno_nombre') or ''))}):</b> "
                            f"{_html_inc.escape(str(ir['admin_interno_nota']))}</div>"
                        )

                    resumen_inc = (
                        f"{sym_g} **#{iid_v} — {ir['titulo']}** · "
                        f"🗓️ {formatear_fecha_hora_legible(ir['fecha_incidencia'])} · "
                        f"🛡️ {'✅' if sup_ok else '⏳'} · 🧭 {'✅' if adm_ok else '⏳'} · {ico_e}"
                    )
                    with st.expander(resumen_inc, expanded=expandir_mi_inc):
                        st.markdown(
                            f"""
                            <div class="notif-card-header">
                                <div class="notif-title">🚨 #{iid_v} — {_html_inc.escape(str(ir['titulo']))}</div>
                                <div>
                                    <span class="notif-badge {cls_g}">{ico_g}</span>
                                    <span class="notif-badge {cls_e}">{ico_e}</span>
                                </div>
                            </div>
                            <div class="notif-meta">
                                📍 <b>{_html_inc.escape(str(ir['localidad']))}</b> · {_html_inc.escape(str(ir['puesto_nombre']))}
                                &nbsp;·&nbsp; 🏷️ {_html_inc.escape(str(ir['categoria']))}
                                &nbsp;·&nbsp; 🗓️ Suceso: {formatear_fecha_hora_legible(ir['fecha_incidencia'])}
                            </div>
                            <div class="notif-body">{_html_inc.escape(str(ir['descripcion']))}</div>
                            <div class="ack-row">{sup_badge}{adm_badge}</div>
                            {notas_html}
                            """,
                            unsafe_allow_html=True,
                        )
                        ruta_ev = ir.get("evidencia_ruta")
                        if ruta_ev and os.path.exists(ruta_ev):
                            ext_ev = os.path.splitext(ruta_ev)[1].lower()
                            if ext_ev in (".jpg", ".jpeg", ".png"):
                                if st.checkbox("📷 Ver foto adjunta", value=False, key=f"chk_ev_mi_{iid_v}"):
                                    st.image(ruta_ev, width=360)


elif modulo_key == "solicitar_permiso":
    st.title("🗓️ Solicitudes de Permisos y Licencias")
    st.caption(
        "Solicita vacaciones, permisos personales, licencias médicas u otros ausentismos indicando el rango de fechas. "
        "Supervisión revisará tu solicitud y podrás consultar aquí su respuesta."
    )

    if es_empleado:
        if not emp_id_usuario:
            st.error("Tu usuario no está vinculado a un perfil de vigilante.")
            st.stop()
        emp_perm_id = emp_id_usuario
    else:
        emp_perm_id = st.selectbox(
            "Vista previa / Solicitar como vigilante",
            empleados_df["id"].tolist(),
            format_func=lambda x: (
                f"{empleados_df.loc[empleados_df['id'] == x, 'codigo'].values[0]} — "
                f"{empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}"
            ),
            key="sel_prev_perm_vig",
        )

    emp_perm_row = empleados_df.loc[empleados_df["id"] == emp_perm_id].iloc[0]

    st.subheader("1. Nueva Solicitud de Permiso")
    with st.container(border=True):
        _mostrar_aviso_form("form_solicitud_permiso_vig")
        _r_form_solicitud_permiso_vig = _form_rev("form_solicitud_permiso_vig")
        with st.form(f"form_solicitud_permiso_vig_{_r_form_solicitud_permiso_vig}"):
            sp1, sp2, sp3 = st.columns([1.4, 1.0, 1.0])
            sp_tipo = sp1.selectbox("Motivo / Tipo de permiso *", TIPOS_PERMISO_AUSENCIA)
            sp_desde = sp2.date_input("📅 Fecha de inicio *", value=date.today() + timedelta(days=1))
            sp_hasta = sp3.date_input("📅 Fecha de fin *", value=date.today() + timedelta(days=1))

            sp_motivo = st.text_area(
                "Explicación / Detalles adicionales",
                placeholder="Indica detalles del permiso, justificante o cualquier observación para tu supervisor...",
                height=110,
            )

            if st.form_submit_button("📤 Enviar Solicitud de Permiso", type="primary", use_container_width=True):
                ok_sp, msg_sp = crear_solicitud_permiso(
                    empleado_id=emp_perm_id,
                    solicitado_por_usuario_id=usuario_actual["id"],
                    tipo_permiso=sp_tipo,
                    fecha_inicio=sp_desde,
                    fecha_fin=sp_hasta,
                    motivo=sp_motivo,
                )
                if ok_sp:
                    _reset_form_y_avisar("form_solicitud_permiso_vig", msg_sp)
                    st.rerun()
                else:
                    st.error(msg_sp)

    st.subheader("2. Mis Solicitudes y Permisos Registrados")
    df_pa_all = cargar_permisos_ausencias()
    mis_pa = df_pa_all[df_pa_all["empleado_id"] == emp_perm_id].copy() if not df_pa_all.empty else pd.DataFrame()

    if mis_pa.empty:
        st.info(f"**{emp_perm_row['nombre']}** aún no tiene solicitudes de permisos ni ausencias registradas.")
    else:
        p1, p2, p3, p4 = st.columns(4)
        p1.metric("Total Registros", len(mis_pa))
        p2.metric("Pendientes", int((mis_pa["estado"] == "PENDIENTE").sum()))
        p3.metric("Aprobados", int((mis_pa["estado"] == "APROBADO").sum()))
        p4.metric("Días Aprobados", int(mis_pa[mis_pa["estado"] == "APROBADO"]["dias_totales"].sum()))

        fp1, fp2, fp3, fp4 = st.columns([1.05, 1.15, 0.95, 1.25])
        mp_per = fp1.selectbox("Período", OPCIONES_PERIODO_PERMISOS, index=0, key="mp_per")
        mp_tipo = fp2.selectbox("Tipo de permiso", ["Todos"] + sorted(mis_pa["tipo_permiso"].dropna().unique().tolist()), key="mp_tipo")
        mp_est = fp3.selectbox("Estado", ["Todos", "PENDIENTE", "APROBADO", "RECHAZADO", "CANCELADO"], key="mp_est")
        mp_q = fp4.text_input("🔍 Buscar", placeholder="Motivo o respuesta...", key="mp_q")

        mp_d1 = mp_d2 = None
        if mp_per == "Rango personalizado":
            cmp1, cmp2 = st.columns(2)
            mp_d1 = cmp1.date_input("Desde", value=date.today() - timedelta(days=30), key="mp_d1")
            mp_d2 = cmp2.date_input("Hasta", value=date.today() + timedelta(days=30), min_value=mp_d1, key="mp_d2")

        mis_pa_fil = aplicar_filtro_periodo(mis_pa, "fecha_inicio", mp_per, mp_d1, mp_d2, col_fecha_fin="fecha_fin")
        if mp_tipo != "Todos":
            mis_pa_fil = mis_pa_fil[mis_pa_fil["tipo_permiso"] == mp_tipo]
        if mp_est != "Todos":
            mis_pa_fil = mis_pa_fil[mis_pa_fil["estado"] == mp_est]
        if mp_q.strip():
            qmp = mp_q.strip().lower()
            mis_pa_fil = mis_pa_fil[
                mis_pa_fil["tipo_permiso"].str.lower().str.contains(qmp, na=False)
                | mis_pa_fil["motivo"].fillna("").str.lower().str.contains(qmp, na=False)
                | mis_pa_fil["comentario_revision"].fillna("").str.lower().str.contains(qmp, na=False)
            ]

        mostrar_mp = st.toggle(
            f"👁️ Mostrar mis solicitudes ({len(mis_pa_fil)} encontradas)",
            value=True,
            key="tog_show_mp",
        )
        if mostrar_mp:
            if mis_pa_fil.empty:
                st.info("No hay solicitudes que coincidan con el filtro aplicado.")
            else:
                mis_pa_pag = paginar_df_ui(mis_pa_fil, "mis_permisos", opciones=(5, 10, 20, 50), default_idx=0)
                tabla_mp = mis_pa_pag.copy()
                tabla_mp["Estado"] = tabla_mp["estado"].map(
                    {
                        "PENDIENTE": "⏳ Pendiente",
                        "APROBADO": "✅ Aprobado",
                        "RECHAZADO": "❌ Rechazado",
                        "CANCELADO": "⚪ Cancelado",
                    }
                ).fillna(tabla_mp["estado"])
                tabla_mp["Origen"] = tabla_mp["origen"].map(
                    {
                        "SOLICITUD_VIGILANTE": "Solicitado por ti",
                        "ASIGNACION_DIRECTA": "Asignado por Supervisión",
                    }
                ).fillna(tabla_mp["origen"])
                tabla_mp["Desde"] = pd.to_datetime(tabla_mp["fecha_inicio"]).dt.strftime("%d/%m/%Y")
                tabla_mp["Hasta"] = pd.to_datetime(tabla_mp["fecha_fin"]).dt.strftime("%d/%m/%Y")
                tabla_mp["Revisado por"] = tabla_mp.apply(
                    lambda r: f"{r['revisado_por_nombre']} ({r['revisado_por_rol']})" if pd.notna(r.get("revisado_por_nombre")) else "—",
                    axis=1,
                )

                st.dataframe(
                    tabla_mp[
                        ["tipo_permiso", "Desde", "Hasta", "dias_totales", "Estado", "Origen", "motivo", "Revisado por", "comentario_revision"]
                    ].rename(
                        columns={
                            "tipo_permiso": "Tipo de Permiso",
                            "dias_totales": "Días",
                            "motivo": "Motivo",
                            "comentario_revision": "Respuesta / Nota",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )


elif modulo_key == "control_personal":
    import html as _html_hr

    es_solo_consulta_rrhh = (usuario_actual["rol"] == "CONTABLE")
    puede_gestionar_rrhh = usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO", "SUPERVISOR")

    emps_all_df = cargar_todos_empleados_rrhh()
    docs_all_df = cargar_documentos_empleado()
    hist_sal_all_df = cargar_historial_salarios_puestos()
    perm_all_df = cargar_permisos_ausencias()
    _, asig_herr_all_df = cargar_inventario_y_asignaciones_herramientas()

    st.title("👥 Gestión de Empleados y Recursos Humanos")

    # Barra superior estilo PeopleFirst (navegación horizontal limpia)
    vistas_rrhh = ["overview", "expediente"]
    etq_vistas_rrhh = {
        "overview": "🏠 Resumen RRHH",
        "expediente": "🗂️ Expediente Digital (360°)",
        "alta": "➕ Alta de Empleado",
        "bajas": "🚪 Bajas y Estados",
    }
    if puede_gestionar_rrhh:
        vistas_rrhh.extend(["alta", "bajas"])

    if st.session_state.get("rrhh_vista") not in vistas_rrhh:
        st.session_state["rrhh_vista"] = "overview"

    nav_cols_hr = st.columns(len(vistas_rrhh), gap="small")
    for idx_nv, vk in enumerate(vistas_rrhh):
        if nav_cols_hr[idx_nv].button(
            etq_vistas_rrhh[vk],
            key=f"hr_top_nav_{vk}",
            type="primary" if st.session_state["rrhh_vista"] == vk else "secondary",
            use_container_width=True,
        ):
            st.session_state["rrhh_vista"] = vk
            st.rerun()

    if es_solo_consulta_rrhh:
        st.info(
            "👁️ **Modo Consulta Contable:** Tienes permiso de consulta sobre expedientes digitales, "
            "datos bancarios, contratos, documentación e historial salarial."
        )

    vista_hr = st.session_state["rrhh_vista"]
    hoy_d = date.today()

    # Métricas compartidas para tarjetas
    activos_df = emps_all_df[emps_all_df["activo"] == 1].copy() if not emps_all_df.empty else pd.DataFrame()
    desv_df = emps_all_df[emps_all_df["activo"] == 0].copy() if not emps_all_df.empty else pd.DataFrame()

    # ==========================================================================
    # VISTA 1: RESUMEN RRHH (Bento Grid 3 filas idéntico a la imagen de referencia)
    # ==========================================================================
    if vista_hr == "overview":
        # Calcular tareas pendientes reales
        pend_perm_df = perm_all_df[perm_all_df["estado"] == "PENDIENTE"] if not perm_all_df.empty else pd.DataFrame()
        n_pend_perm = len(pend_perm_df)

        # Documentos próximos a vencer (<= 30 días) o vencidos + empleados activos sin cédula o cuenta bancaria
        docs_por_vencer = 0
        if not docs_all_df.empty:
            for _, dr in docs_all_df.iterrows():
                fv_s = str(dr.get("fecha_vencimiento") or "").strip()
                if fv_s:
                    try:
                        if (date.fromisoformat(fv_s[:10]) - hoy_d).days <= 30:
                            docs_por_vencer += 1
                    except ValueError:
                        pass
        sin_datos_comp = 0
        if not activos_df.empty:
            sin_datos_comp = int(
                (
                    activos_df["cedula"].fillna("").str.strip().eq("")
                    | activos_df["cuenta_bancaria"].fillna("").str.strip().eq("")
                ).sum()
            )
        n_tarea_docs = docs_por_vencer + sin_datos_comp

        # Contratos temporales / por servicios para seguimiento
        n_contratos_rev = (
            int(activos_df["tipo_contrato"].isin(["Temporal", "Por servicios"]).sum())
            if not activos_df.empty
            else 0
        )
        total_tareas_hr = n_pend_perm + n_tarea_docs + n_contratos_rev

        # ------------------------------------------------------------------
        # FILA 1: TAREAS PENDIENTES (izq 65%) + ACCESOS RÁPIDOS (der 35%)
        # ------------------------------------------------------------------
        r1_izq, r1_der = st.columns([1.95, 1.05], gap="medium")

        with r1_izq:
            with st.container(border=True):
                badge_new_html = (
                    f"<span class='hr-badge-new'>Nuevas ({total_tareas_hr})</span>"
                    if total_tareas_hr > 0
                    else "<span class='hr-badge-ok'>Al día</span>"
                )
                st.markdown(
                    f"""
                    <div class="hr-card-hdr">
                        <span class="hr-sec-title">📌 Mis Tareas RRHH ({total_tareas_hr})</span>
                        <span class="hr-sub-hint">Seguimiento operativo y documental de la plantilla</span>
                        {badge_new_html}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                tc1, tc2, tc3 = st.columns(3, gap="small")

                # Tarea 1: Aprobación de permisos / ausencias
                with tc1:
                    if n_pend_perm > 0:
                        nom_p1 = _html_hr.escape(str(pend_perm_df.iloc[0]["nombre_empleado"]))
                        t_sub1 = f"{n_pend_perm} solicitud(es) pendiente(s)"
                        t_tit1 = f"Aprobar ausencia de {nom_p1}"
                        pill_cls1, pill_txt1 = "hr-pill-amber", f"{n_pend_perm} por revisar"
                    else:
                        t_tit1 = "Solicitudes de permisos"
                        t_sub1 = "Sin solicitudes pendientes hoy"
                        pill_cls1, pill_txt1 = "hr-pill-green", "Todo al día"
                    st.markdown(
                        f"""
                        <div class="hr-task-box">
                            <div>
                                <div style="font-size:1.25rem;">📅</div>
                                <div class="hr-task-title">{t_tit1}</div>
                                <div class="hr-task-sub">{t_sub1}</div>
                            </div>
                            <span class="hr-pill-bar {pill_cls1}">{pill_txt1}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if permisos.get("disponibilidad_permisos", False):
                        if st.button("Abrir Permisos", key="hr_t1_go", use_container_width=True):
                            st.session_state["modulo_key"] = "disponibilidad_permisos"
                            st.rerun()

                # Tarea 2: Expedientes y documentación
                with tc2:
                    if n_tarea_docs > 0:
                        t_tit2 = "Expedientes y documentos"
                        t_sub2 = f"{docs_por_vencer} doc. por vencer · {sin_datos_comp} ficha(s) incompleta(s)"
                        pill_cls2, pill_txt2 = "hr-pill-amber", f"{n_tarea_docs} alertas"
                    else:
                        t_tit2 = "Documentación al día"
                        t_sub2 = "Cédulas, contratos y cuentas completas"
                        pill_cls2, pill_txt2 = "hr-pill-green", "Completo"
                    st.markdown(
                        f"""
                        <div class="hr-task-box">
                            <div>
                                <div style="font-size:1.25rem;">📁</div>
                                <div class="hr-task-title">{t_tit2}</div>
                                <div class="hr-task-sub">{t_sub2}</div>
                            </div>
                            <span class="hr-pill-bar {pill_cls2}">{pill_txt2}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button("Revisar Expedientes", key="hr_t2_go", use_container_width=True):
                        st.session_state["rrhh_vista"] = "expediente"
                        st.rerun()

                # Tarea 3: Contratos y revisión salarial
                with tc3:
                    t_tit3 = "Contratos y salarios"
                    t_sub3 = f"{n_contratos_rev} contrato(s) temporal/servicios activo(s)"
                    pill_cls3 = "hr-pill-blue" if n_contratos_rev > 0 else "hr-pill-green"
                    pill_txt3 = f"{n_contratos_rev} en seguimiento" if n_contratos_rev > 0 else "Estables"
                    st.markdown(
                        f"""
                        <div class="hr-task-box">
                            <div>
                                <div style="font-size:1.25rem;">💵</div>
                                <div class="hr-task-title">{t_tit3}</div>
                                <div class="hr-task-sub">{t_sub3}</div>
                            </div>
                            <span class="hr-pill-bar {pill_cls3}">{pill_txt3}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                    if st.button("Ver Salarios", key="hr_t3_go", use_container_width=True):
                        st.session_state["rrhh_vista"] = "expediente"
                        st.rerun()

        with r1_der:
            with st.container(border=True):
                st.markdown(
                    """
                    <div class="hr-card-hdr">
                        <span class="hr-sec-title">⚡ Accesos Rápidos (6)</span>
                        <span class="hr-sub-hint">1 clic</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                sc1, sc2, sc3 = st.columns(3, gap="small")
                if puede_gestionar_rrhh:
                    if sc1.button("➕\nNuevo", key="hr_sc_new", use_container_width=True, help="Dar de alta un empleado"):
                        st.session_state["rrhh_vista"] = "alta"
                        st.rerun()
                else:
                    if sc1.button("💼\nNómina", key="hr_sc_nom", use_container_width=True, help="Ir a Finanzas y Nómina"):
                        st.session_state["modulo_key"] = "finanzas_contabilidad"
                        st.rerun()

                if sc2.button("🗂️\nExpediente", key="hr_sc_exp", use_container_width=True, help="Abrir Expediente Digital 360°"):
                    st.session_state["rrhh_vista"] = "expediente"
                    st.rerun()

                if permisos.get("disponibilidad_permisos", False):
                    if sc3.button("📅\nPermisos", key="hr_sc_perm", use_container_width=True, help="Vacaciones y permisos"):
                        st.session_state["modulo_key"] = "disponibilidad_permisos"
                        st.rerun()
                else:
                    if sc3.button("📊\nCostes B2B", key="hr_sc_dc", use_container_width=True, help="Dashboard de costes"):
                        st.session_state["modulo_key"] = "dashboard_costes"
                        st.rerun()

                sc4, sc5, sc6 = st.columns(3, gap="small")
                if permisos.get("control_disciplinario", False):
                    if sc4.button("⚖️\nFaltas", key="hr_sc_disc", use_container_width=True, help="Control Disciplinario"):
                        st.session_state["modulo_key"] = "control_disciplinario"
                        st.rerun()
                else:
                    sc4.button("🏦\nBancos", key="hr_sc_bnc", disabled=True, use_container_width=True)

                if permisos.get("control_herramientas", False):
                    if sc5.button("🧰\nEquipos", key="hr_sc_herr", use_container_width=True, help="Control de Herramientas"):
                        st.session_state["modulo_key"] = "control_herramientas"
                        st.rerun()
                else:
                    sc5.button("📄\nContratos", key="hr_sc_ctr", disabled=True, use_container_width=True)

                if permisos.get("prediccion_ml", False):
                    if sc6.button("🧠\nRotación", key="hr_sc_ml", use_container_width=True, help="Predicción de Rotación (ML)"):
                        st.session_state["modulo_key"] = "prediccion_ml"
                        st.rerun()
                elif puede_gestionar_rrhh:
                    if sc6.button("🚪\nBajas", key="hr_sc_baja", use_container_width=True, help="Desvinculaciones y estados"):
                        st.session_state["rrhh_vista"] = "bajas"
                        st.rerun()
                else:
                    if sc6.button("🧾\nFacturas", key="hr_sc_fac", use_container_width=True, help="Ir a Finanzas"):
                        st.session_state["modulo_key"] = "finanzas_contabilidad"
                        st.rerun()

        # ------------------------------------------------------------------
        # FILA 2: AUSENCIAS (1/3) | AMONESTACIONES (1/3) | DOCUMENTOS (1/3)
        # ------------------------------------------------------------------
        r2_1, r2_2, r2_3 = st.columns(3, gap="medium")

        # Bloque 2A: Ausencias y Vacaciones (conectado en tiempo real a permisos_ausencias)
        with r2_1:
            with st.container(border=True):
                st.markdown(
                    """
                    <div class="hr-card-hdr">
                        <span class="hr-sec-title">🏖️ Ausencias y Vacaciones</span>
                        <span class="hr-sub-hint">En curso / Aprobadas</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                dias_med = 0
                dias_vac = 0
                act_med_hoy = 0
                act_vac_hoy = 0
                if not perm_all_df.empty:
                    aprob_p = perm_all_df[perm_all_df["estado"] == "APROBADO"].copy()
                    if not aprob_p.empty:
                        aprob_p["_fi"] = pd.to_datetime(aprob_p["fecha_inicio"], errors="coerce").dt.date
                        aprob_p["_ff"] = pd.to_datetime(aprob_p["fecha_fin"], errors="coerce").dt.date
                        es_med = aprob_p["tipo_permiso"].str.lower().str.contains("médic|baja|incapacidad", na=False)
                        dias_med = int(aprob_p[es_med]["dias_totales"].sum())
                        dias_vac = int(aprob_p[~es_med]["dias_totales"].sum())
                        hoy_mask = (aprob_p["_fi"] <= hoy_d) & (aprob_p["_ff"] >= hoy_d)
                        act_med_hoy = int(aprob_p[es_med & hoy_mask]["empleado_id"].nunique())
                        act_vac_hoy = int(aprob_p[(~es_med) & hoy_mask]["empleado_id"].nunique())

                ab1, ab2 = st.columns(2, gap="small")
                ab1.markdown(
                    f"""
                    <div class="hr-abs-box">
                        <div class="hr-abs-icon">🩺</div>
                        <div class="hr-abs-lbl">Baja / Médica</div>
                        <div class="hr-abs-num">{dias_med}</div>
                        <div class="hr-abs-sub">Días ({act_med_hoy} hoy)</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                ab2.markdown(
                    f"""
                    <div class="hr-abs-box">
                        <div class="hr-abs-icon">🌴</div>
                        <div class="hr-abs-lbl">Vacaciones / Perm.</div>
                        <div class="hr-abs-num">{dias_vac}</div>
                        <div class="hr-abs-sub">Días ({act_vac_hoy} hoy)</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.markdown("<div style='height:0.45rem;'></div>", unsafe_allow_html=True)
                if permisos.get("disponibilidad_permisos", False):
                    if st.button("➕ Registrar / Ver Permisos", key="hr_btn_reg_aus", use_container_width=True):
                        st.session_state["modulo_key"] = "disponibilidad_permisos"
                        st.rerun()
                else:
                    st.caption("Consulta detallada disponible en cada Expediente Digital.")

        # Bloque 2B: Amonestaciones y Llamados de Atención Recientes (desde faltas_disciplinarias)
        with r2_2:
            with st.container(border=True):
                n_faltas_tot = len(faltas_df)
                st.markdown(
                    f"""
                    <div class="hr-card-hdr">
                        <span class="hr-sec-title">⚖️ Amonestaciones ({n_faltas_tot})</span>
                        <span class="hr-sub-hint">Último registro</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if faltas_df.empty:
                    st.markdown(
                        "<div class='hr-feedback-box'>✅ No existen amonestaciones ni llamados de atención registrados.</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    ult_f = faltas_df.iloc[0]
                    emp_uf = _html_hr.escape(str(ult_f["empleado"]))
                    tipo_uf = _html_hr.escape(str(ult_f["tipo"]))
                    grav_uf = _html_hr.escape(str(ult_f["gravedad"]))
                    desc_uf = _html_hr.escape(str(ult_f["descripcion"] or "")[:145])
                    fec_uf = formatear_fecha_hora_legible(ult_f["fecha"])
                    st.markdown(
                        f"""
                        <div class="hr-feedback-box">
                            <div style="font-weight:800; color:#0f172a;">👤 {emp_uf} <span style="font-weight:500; color:#64748b; font-size:0.76rem;">· {fec_uf}</span></div>
                            <div style="color:#0369a1; font-weight:700; margin:0.15rem 0;">{tipo_uf} ({grav_uf})</div>
                            <div style="color:#334155;">{desc_uf}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                st.markdown("<div style='height:0.45rem;'></div>", unsafe_allow_html=True)
                if permisos.get("control_disciplinario", False):
                    fb1, fb2 = st.columns(2, gap="small")
                    if fb1.button("📋 Ver historial", key="hr_fb_ver", use_container_width=True):
                        st.session_state["modulo_key"] = "control_disciplinario"
                        st.rerun()
                    if fb2.button("➕ Nueva falta", key="hr_fb_new", type="primary", use_container_width=True):
                        st.session_state["modulo_key"] = "control_disciplinario"
                        st.rerun()
                else:
                    st.caption("El historial disciplinario completo es visible en el Expediente Digital.")

        # Bloque 2C: Documentos y Contratos Recientes (desde documentos_empleado)
        with r2_3:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="hr-card-hdr">
                        <span class="hr-sec-title">📁 Documentos y Contratos ({len(docs_all_df)})</span>
                        <span class="hr-sub-hint">Recientes</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if docs_all_df.empty:
                    st.markdown(
                        "<div class='hr-feedback-box'>📄 Aún no se han subido documentos digitales (cédula, contratos, licencias). Sube el primero desde <b>Expediente Digital</b>.</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    rows_doc_html = []
                    for _, dr in docs_all_df.head(4).iterrows():
                        ext_d = os.path.splitext(str(dr.get("archivo_nombre") or ""))[1].upper().replace(".", "") or "PDF"
                        tit_d = _html_hr.escape(str(dr["titulo"])[:26])
                        cod_d = _html_hr.escape(str(dr["codigo_empleado"]))
                        fec_d = str(dr.get("fecha_carga") or "")[:10]
                        rows_doc_html.append(
                            f"<div class='hr-doc-row'>"
                            f"<span><span class='hr-doc-tag'>{ext_d}</span><b>{cod_d}</b> · {tit_d}</span>"
                            f"<span style='color:#64748b; font-size:0.75rem;'>{fec_d}</span>"
                            f"</div>"
                        )
                    st.markdown("".join(rows_doc_html), unsafe_allow_html=True)
                st.markdown("<div style='height:0.45rem;'></div>", unsafe_allow_html=True)
                if st.button("📂 Abrir Expedientes y Documentos", key="hr_docs_all_btn", use_container_width=True):
                    st.session_state["rrhh_vista"] = "expediente"
                    st.rerun()

        # ------------------------------------------------------------------
        # FILA 3: MI PLANTILLA (1/3) | ESTADOS DEL PERSONAL (1/3) | CONTRATOS Y ROTACIÓN (1/3)
        # ------------------------------------------------------------------
        r3_1, r3_2, r3_3 = st.columns(3, gap="medium")

        # Bloque 3A: Mi Plantilla (Avatares + Selector directo a Expediente 360°)
        with r3_1:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="hr-card-hdr">
                        <span class="hr-sec-title">👥 Mi Plantilla ({len(activos_df)})</span>
                        <span class="hr-sub-hint">{len(emps_all_df)} total hist.</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if emps_all_df.empty:
                    st.info("No hay empleados registrados.")
                else:
                    paleta_av = ["#0284c7", "#0f766e", "#d97706", "#4f46e5", "#0369a1", "#059669", "#7c3aed", "#b45309"]
                    color_est = {
                        "Activo": "#22c55e",
                        "De vacaciones": "#38bdf8",
                        "Suspendido": "#f59e0b",
                        "De baja": "#ef4444",
                        "Desvinculado": "#64748b",
                    }
                    av_items = []
                    for i_av, (_, er_av) in enumerate(emps_all_df.head(8).iterrows()):
                        ini = _html_hr.escape(_iniciales_nombre(er_av["nombre"]))
                        nc = _html_hr.escape(_nombre_corto_avatar(er_av["nombre"]))
                        bg_c = paleta_av[i_av % len(paleta_av)] if int(er_av["activo"]) == 1 else "#94a3b8"
                        dot_c = color_est.get(str(er_av["estado_laboral"]), "#22c55e")
                        av_items.append(
                            f"<div class='hr-avatar-item' title='{_html_hr.escape(str(er_av['nombre']))} ({er_av['estado_laboral']})'>"
                            f"<div class='hr-avatar-circle' style='background:{bg_c};'>{ini}"
                            f"<span class='hr-status-dot' style='background:{dot_c};'></span></div>"
                            f"<div class='hr-avatar-name'>{nc}</div>"
                            f"</div>"
                        )
                    st.markdown(f"<div class='hr-avatar-grid'>{''.join(av_items)}</div>", unsafe_allow_html=True)

                    emp_quick_id = st.selectbox(
                        "Abrir expediente rápido",
                        emps_all_df["id"].tolist(),
                        format_func=lambda eid: (
                            f"{emps_all_df.loc[emps_all_df['id'] == eid, 'codigo'].values[0]} — "
                            f"{emps_all_df.loc[emps_all_df['id'] == eid, 'nombre'].values[0]} "
                            f"({emps_all_df.loc[emps_all_df['id'] == eid, 'estado_laboral'].values[0]})"
                        ),
                        key="hr_quick_emp_sel",
                        label_visibility="collapsed",
                    )
                    if st.button("🔎 Abrir Expediente 360°", key="hr_quick_open_exp", type="primary", use_container_width=True):
                        st.session_state["rrhh_emp_sel_id"] = int(emp_quick_id)
                        st.session_state["rrhh_vista"] = "expediente"
                        st.rerun()

        # Bloque 3B: Estados del Personal
        with r3_2:
            with st.container(border=True):
                st.markdown(
                    """
                    <div class="hr-card-hdr">
                        <span class="hr-sec-title">📊 Estados del Personal</span>
                        <span class="hr-sub-hint">Situación actual</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                n_est_act = int((emps_all_df["estado_laboral"] == "Activo").sum()) if not emps_all_df.empty else 0
                n_est_vb = int(emps_all_df["estado_laboral"].isin(["De vacaciones", "De baja"]).sum()) if not emps_all_df.empty else 0
                n_est_sd = int(emps_all_df["estado_laboral"].isin(["Suspendido", "Desvinculado"]).sum()) if not emps_all_df.empty else 0

                st.markdown(
                    f"""
                    <div class="hr-stat-grid">
                        <div>
                            <div class="hr-stat-num" style="color:#15803d;">{n_est_act}</div>
                            <div class="hr-stat-lbl">🟢 Activos<br>operativos</div>
                        </div>
                        <div>
                            <div class="hr-stat-num" style="color:#0284c7;">{n_est_vb}</div>
                            <div class="hr-stat-lbl">🏖️ Vacaciones<br>o De baja</div>
                        </div>
                        <div>
                            <div class="hr-stat-num" style="color:#b45309;">{n_est_sd}</div>
                            <div class="hr-stat-lbl">⏸️ Suspendidos<br>o Salidas</div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.caption(
                    f"Tarifa promedio activa: **{fmt_mon(float(activos_df['tarifa_hora_base'].mean()) if not activos_df.empty else 0.0)}/h** · "
                    f"Ex-empleados con historial preservado: **{len(desv_df)}**"
                )
                if puede_gestionar_rrhh:
                    if st.button("🚪 Gestionar Estados / Bajas", key="hr_btn_go_bajas", use_container_width=True):
                        st.session_state["rrhh_vista"] = "bajas"
                        st.rerun()

        # Bloque 3C: Contratos y Rotación
        with r3_3:
            with st.container(border=True):
                st.markdown(
                    """
                    <div class="hr-card-hdr">
                        <span class="hr-sec-title">📈 Contratos y Rotación</span>
                        <span class="hr-sub-hint">Plantilla activa</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                c_ind = int((activos_df["tipo_contrato"] == "Indefinido").sum()) if not activos_df.empty else 0
                c_fij = int((activos_df["tipo_contrato"] == "Fijo").sum()) if not activos_df.empty else 0
                c_tem = int((activos_df["tipo_contrato"] == "Temporal").sum()) if not activos_df.empty else 0
                c_ser = int((activos_df["tipo_contrato"] == "Por servicios").sum()) if not activos_df.empty else 0

                st.markdown(
                    f"""
                    <div class="hr-contract-track">
                        <div class="hr-contract-node">
                            <span class="hr-contract-cnt" style="background:#0f766e;">{c_ind}</span>
                            <div class="hr-contract-lbl">Indef.</div>
                        </div>
                        <div class="hr-contract-node">
                            <span class="hr-contract-cnt" style="background:#0284c7;">{c_fij}</span>
                            <div class="hr-contract-lbl">Fijo</div>
                        </div>
                        <div class="hr-contract-node">
                            <span class="hr-contract-cnt" style="background:#d97706;">{c_tem}</span>
                            <div class="hr-contract-lbl">Temp.</div>
                        </div>
                        <div class="hr-contract-node">
                            <span class="hr-contract-cnt" style="background:#6366f1;">{c_ser}</span>
                            <div class="hr-contract-lbl">Serv.</div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.caption(
                    f"Cambios salariales/puesto registrados: **{len(hist_sal_all_df)}** · "
                    f"Salidas históricas: **{len(desv_df)}**"
                )
                if permisos.get("prediccion_ml", False):
                    if st.button("🧠 Ver Predicción de Rotación (ML)", key="hr_btn_go_ml", use_container_width=True):
                        st.session_state["modulo_key"] = "prediccion_ml"
                        st.rerun()

        # Directorio general compacto (con filtro de estado y búsqueda)
        st.subheader("📋 Directorio General de Empleados")
        with st.container(border=True):
            fd1, fd2, fd3, fd4 = st.columns([1.1, 1.0, 1.0, 1.3])
            f_est_dir = fd1.selectbox("Estado laboral", ["Activos (sin bajas)", "Todos (incl. Desvinculados)"] + ESTADOS_LABORALES, key="hr_dir_est")
            f_con_dir = fd2.selectbox("Tipo de contrato", ["Todos"] + TIPOS_CONTRATO, key="hr_dir_con")
            f_bnc_dir = fd3.selectbox("Datos bancarios", ["Todos", "Con cuenta registrada", "Sin cuenta"], key="hr_dir_bnc")
            f_q_dir = fd4.text_input("🔍 Buscar", placeholder="Nombre, código, cédula o RFID...", key="hr_dir_q")

            df_dir = emps_all_df.copy()
            if not df_dir.empty:
                if f_est_dir == "Activos (sin bajas)":
                    df_dir = df_dir[df_dir["activo"] == 1]
                elif f_est_dir != "Todos (incl. Desvinculados)":
                    df_dir = df_dir[df_dir["estado_laboral"] == f_est_dir]
                if f_con_dir != "Todos":
                    df_dir = df_dir[df_dir["tipo_contrato"] == f_con_dir]
                if f_bnc_dir == "Con cuenta registrada":
                    df_dir = df_dir[df_dir["cuenta_bancaria"].fillna("").str.strip() != ""]
                elif f_bnc_dir == "Sin cuenta":
                    df_dir = df_dir[df_dir["cuenta_bancaria"].fillna("").str.strip() == ""]
                if f_q_dir.strip():
                    qd = f_q_dir.strip().lower()
                    df_dir = df_dir[
                        df_dir["nombre"].str.lower().str.contains(qd, na=False)
                        | df_dir["codigo"].str.lower().str.contains(qd, na=False)
                        | df_dir["cedula"].fillna("").str.lower().str.contains(qd, na=False)
                        | df_dir["uid_rfid"].fillna("").str.lower().str.contains(qd, na=False)
                        | df_dir["banco_nombre"].fillna("").str.lower().str.contains(qd, na=False)
                    ]

            mostrar_dir_hr = st.toggle(f"👁️ Mostrar directorio ({len(df_dir)} empleados)", value=True, key="tog_hr_dir")
            if mostrar_dir_hr:
                if df_dir.empty:
                    st.info("No hay empleados que coincidan con los filtros seleccionados.")
                else:
                    df_dir_pag = paginar_df_ui(df_dir, "hr_dir", opciones=(10, 20, 50), default_idx=0)
                    v_dir = df_dir_pag.copy()
                    v_dir["Tarifa Base"] = v_dir["tarifa_hora_base"].apply(lambda x: f"{fmt_mon(x)}/h")
                    v_dir["Puesto"] = v_dir["puesto_asignado_nombre"].fillna("Sin puesto fijo")
                    v_dir["Banco / Cuenta"] = v_dir.apply(
                        lambda r: (
                            f"{r['banco_nombre']} · {r['cuenta_bancaria']}"
                            if str(r.get("cuenta_bancaria") or "").strip()
                            else "Sin registrar"
                        ),
                        axis=1,
                    )
                    st.dataframe(
                        v_dir[
                            [
                                "codigo", "nombre", "cedula", "estado_laboral", "tipo_contrato",
                                "cargo", "Puesto", "Tarifa Base", "fecha_ingreso", "Banco / Cuenta", "telefono",
                            ]
                        ].rename(
                            columns={
                                "codigo": "Código",
                                "nombre": "Nombre",
                                "cedula": "Cédula / DNI",
                                "estado_laboral": "Estado",
                                "tipo_contrato": "Contrato",
                                "cargo": "Cargo",
                                "fecha_ingreso": "Ingreso",
                                "telefono": "Teléfono",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )

    # ==========================================================================
    # VISTA 2: EXPEDIENTE DIGITAL 360° (Con acceso de consulta para CONTABLE)
    # ==========================================================================
    elif vista_hr == "expediente":
        if emps_all_df.empty:
            st.info("No hay empleados registrados en el sistema.")
        else:
            fe1, fe2 = st.columns([1.2, 2.2], vertical_alignment="center")
            inc_desv_exp = fe1.toggle(
                f"🗃️ Incluir desvinculados ({len(desv_df)})",
                value=True,
                key="hr_exp_inc_desv",
            )
            pool_exp = emps_all_df if inc_desv_exp else activos_df
            if pool_exp.empty:
                st.info("No hay empleados en el filtro seleccionado.")
            else:
                ids_pool = pool_exp["id"].tolist()
                sel_prev_id = st.session_state.get("rrhh_emp_sel_id")
                idx_exp_def = ids_pool.index(sel_prev_id) if sel_prev_id in ids_pool else 0
                emp_exp_id = fe2.selectbox(
                    "Selecciona el empleado para abrir su Expediente Digital",
                    ids_pool,
                    index=idx_exp_def,
                    format_func=lambda eid: (
                        f"{pool_exp.loc[pool_exp['id'] == eid, 'codigo'].values[0]} — "
                        f"{pool_exp.loc[pool_exp['id'] == eid, 'nombre'].values[0]} "
                        f"[{pool_exp.loc[pool_exp['id'] == eid, 'estado_laboral'].values[0]}]"
                    ),
                    key="hr_exp_emp_select",
                )
                st.session_state["rrhh_emp_sel_id"] = int(emp_exp_id)
                er = pool_exp.loc[pool_exp["id"] == emp_exp_id].iloc[0]

                est_e = str(er["estado_laboral"])
                cls_est_e = {
                    "Activo": "perm-badge-ok",
                    "De vacaciones": "notif-informativo",
                    "Suspendido": "perm-badge-pend",
                    "De baja": "perm-badge-rej",
                    "Desvinculado": "notif-leida",
                }.get(est_e, "notif-leida")

                salida_html_e = (
                    f" · 🚪 Salida: <b>{_html_hr.escape(str(er.get('fecha_salida') or ''))}</b>"
                    f" ({_html_hr.escape(str(er.get('motivo_salida') or ''))})"
                    if est_e == "Desvinculado"
                    else ""
                )
                st.markdown(
                    (
                        '<div class="profile-card" style="margin-bottom:0.85rem;">'
                        '<div class="profile-header">'
                        f'<span class="profile-name" style="font-size:1.08rem;">🪪 {_html_hr.escape(str(er["nombre"]))} '
                        f'<span class="profile-user">{_html_hr.escape(str(er["codigo"]))}</span></span>'
                        f'<span class="notif-badge {cls_est_e}">{est_e}</span>'
                        '</div>'
                        '<div class="profile-zone" style="margin-top:0.35rem; margin-bottom:0;">'
                        f'💼 <b>{_html_hr.escape(str(er["cargo"]))}</b> · '
                        f'📄 Contrato: <b>{_html_hr.escape(str(er["tipo_contrato"]))}</b> · '
                        f'💵 Tarifa: <b>{fmt_mon(float(er["tarifa_hora_base"]))}/h</b> · '
                        f'📅 Ingreso: <b>{_html_hr.escape(str(er.get("fecha_ingreso") or "—"))}</b>'
                        f'{salida_html_e}'
                        '</div>'
                        '</div>'
                    ),
                    unsafe_allow_html=True,
                )

                t_datos, t_docs, t_sal, t_asist, t_hist = st.tabs([
                    "🪪 Datos Personales y Bancarios",
                    "📁 Documentación y Contratos",
                    "💵 Historial Salarial y Puestos",
                    "⏱️ Asistencias, Pagos y Herramientas",
                    "⚖️ Amonestaciones, Permisos e Incidencias",
                ])

                # --- TAB 1: DATOS PERSONALES Y BANCARIOS ---
                with t_datos:
                    puesto_txt_e = (
                        f"[{er['puesto_asignado_localidad']}] {er['puesto_asignado_nombre']}"
                        if pd.notna(er.get("puesto_asignado_nombre"))
                        else "Sin puesto fijo asignado"
                    )
                    if es_solo_consulta_rrhh:
                        st.markdown(
                            f"""
                            <div class="hr-info-grid">
                                <div>
                                    <div class="hr-info-k">Cédula / Documento</div>
                                    <div class="hr-info-v">{_html_hr.escape(str(er.get('cedula') or 'No registrada'))}</div>
                                    <div class="hr-info-k">Teléfono</div>
                                    <div class="hr-info-v">{_html_hr.escape(str(er.get('telefono') or '—'))}</div>
                                    <div class="hr-info-k">Dirección</div>
                                    <div class="hr-info-v">{_html_hr.escape(str(er.get('direccion') or 'No registrada'))}</div>
                                    <div class="hr-info-k">Contacto de Emergencia</div>
                                    <div class="hr-info-v">{_html_hr.escape(str(er.get('contacto_emergencia_nombre') or '—'))} ({_html_hr.escape(str(er.get('contacto_emergencia_tel') or '—'))})</div>
                                </div>
                                <div>
                                    <div class="hr-info-k">🏦 Banco / Entidad</div>
                                    <div class="hr-info-v">{_html_hr.escape(str(er.get('banco_nombre') or 'No registrado'))} ({_html_hr.escape(str(er.get('tipo_cuenta_bancaria') or 'Corriente'))})</div>
                                    <div class="hr-info-k">💳 Número de Cuenta / IBAN</div>
                                    <div class="hr-info-v"><code>{_html_hr.escape(str(er.get('cuenta_bancaria') or 'No registrada'))}</code></div>
                                    <div class="hr-info-k">📄 Contrato y Puesto</div>
                                    <div class="hr-info-v">{_html_hr.escape(str(er['tipo_contrato']))} · {_html_hr.escape(puesto_txt_e)}</div>
                                    <div class="hr-info-k">💵 Tarifa Base / Ingreso</div>
                                    <div class="hr-info-v">{fmt_mon(float(er['tarifa_hora_base']))}/h · Ingreso: {_html_hr.escape(str(er.get('fecha_ingreso') or '—'))}</div>
                                </div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    else:
                        with st.container(border=True):
                            with st.form(f"form_exp_edit_{emp_exp_id}"):
                                st.markdown("**Datos Personales y Contacto de Emergencia**")
                                c1, c2, c3 = st.columns(3)
                                ed_nom = c1.text_input("Nombre completo *", value=str(er["nombre"]))
                                ed_ced = c2.text_input("Cédula / DNI", value=str(er.get("cedula") or ""))
                                ed_tel = c3.text_input("Teléfono", value=str(er.get("telefono") or ""))

                                c4, c5, c6 = st.columns([1.4, 1.0, 1.0])
                                ed_dir = c4.text_input("Dirección de residencia", value=str(er.get("direccion") or ""))
                                ed_em_nom = c5.text_input("Contacto de emergencia", value=str(er.get("contacto_emergencia_nombre") or ""))
                                ed_em_tel = c6.text_input("Tel. emergencia", value=str(er.get("contacto_emergencia_tel") or ""))

                                st.markdown("**🏦 Datos Bancarios para Nómina**")
                                b1, b2, b3 = st.columns([1.1, 1.5, 0.9])
                                ed_bnc = b1.text_input("Banco / Entidad", value=str(er.get("banco_nombre") or ""))
                                ed_cta = b2.text_input("N.º de Cuenta / IBAN", value=str(er.get("cuenta_bancaria") or ""))
                                tipos_cta = ["Corriente", "Ahorro", "Nómina", "Otro"]
                                idx_tc = tipos_cta.index(er["tipo_cuenta_bancaria"]) if er.get("tipo_cuenta_bancaria") in tipos_cta else 0
                                ed_tcta = b3.selectbox("Tipo de cuenta", tipos_cta, index=idx_tc)

                                st.markdown("**📄 Contrato, Puesto y Condiciones Laborales**")
                                l1, l2, l3, l4 = st.columns(4)
                                ed_cargo = l1.text_input("Cargo", value=str(er["cargo"]))
                                p_opts_ed = [None] + puestos_df["id"].tolist()
                                p_cur_val = int(er["puesto_asignado_id"]) if pd.notna(er.get("puesto_asignado_id")) else None
                                idx_p_ed = p_opts_ed.index(p_cur_val) if p_cur_val in p_opts_ed else 0
                                ed_puesto = l2.selectbox(
                                    "Puesto asignado",
                                    p_opts_ed,
                                    index=idx_p_ed,
                                    format_func=lambda x: "Sin puesto fijo" if x is None else (
                                        f"[{puestos_df.loc[puestos_df['id'] == x, 'localidad'].values[0]}] "
                                        f"{puestos_df.loc[puestos_df['id'] == x, 'nombre'].values[0]}"
                                    ),
                                )
                                idx_con_e = TIPOS_CONTRATO.index(er["tipo_contrato"]) if er["tipo_contrato"] in TIPOS_CONTRATO else 0
                                ed_con = l3.selectbox("Tipo de contrato", TIPOS_CONTRATO, index=idx_con_e)
                                try:
                                    fi_val_ed = date.fromisoformat(str(er.get("fecha_ingreso") or "")[:10])
                                except ValueError:
                                    fi_val_ed = hoy_d
                                ed_fi = l4.date_input("Fecha de ingreso", value=fi_val_ed)

                                l5, l6, l7 = st.columns(3)
                                ed_tar_mon = l5.number_input(
                                    f"Tarifa base ({moneda_sim}/h)",
                                    min_value=0.5,
                                    max_value=50000.0,
                                    value=max(0.5, conv(float(er["tarifa_hora_base"]))),
                                    step=0.25,
                                )
                                ed_rfid = l6.text_input("Tarjeta / Token RFID", value=str(er.get("uid_rfid") or ""))
                                ed_dist = l7.number_input(
                                    "Distancia domicilio (km)",
                                    min_value=0.5,
                                    max_value=200.0,
                                    value=float(er.get("distancia_domicilio_km") or 10.0),
                                    step=0.5,
                                )
                                ed_notas = st.text_area("Observaciones RRHH", value=str(er.get("notas_rrhh") or ""), height=80)

                                if st.form_submit_button("💾 Guardar Expediente Digital", type="primary", use_container_width=True):
                                    ok_upd, msg_upd = actualizar_expediente_empleado(
                                        empleado_id=int(emp_exp_id),
                                        nombre=ed_nom,
                                        cedula=ed_ced,
                                        telefono=ed_tel,
                                        direccion=ed_dir,
                                        contacto_emergencia_nombre=ed_em_nom,
                                        contacto_emergencia_tel=ed_em_tel,
                                        banco_nombre=ed_bnc,
                                        cuenta_bancaria=ed_cta,
                                        tipo_cuenta_bancaria=ed_tcta,
                                        cargo=ed_cargo,
                                        puesto_asignado_id=ed_puesto,
                                        tipo_contrato=ed_con,
                                        fecha_ingreso_str=ed_fi.isoformat(),
                                        tarifa_hora_base_eur=round(ed_tar_mon / moneda_tasa, 4),
                                        uid_rfid=ed_rfid,
                                        distancia_domicilio_km=ed_dist,
                                        notas_rrhh=ed_notas,
                                        registrado_por=usuario_actual["username"],
                                    )
                                    if ok_upd:
                                        st.success(msg_upd)
                                        st.rerun()
                                    else:
                                        st.error(msg_upd)

                # --- TAB 2: DOCUMENTACIÓN Y CONTRATOS ---
                with t_docs:
                    docs_emp = docs_all_df[docs_all_df["empleado_id"] == emp_exp_id].copy() if not docs_all_df.empty else pd.DataFrame()
                    if docs_emp.empty:
                        st.info("Este empleado aún no tiene documentos digitales cargados (cédula, contrato, certificados o licencias).")
                    else:
                        def _estado_vig_doc(fv):
                            fv_s = str(fv or "").strip()
                            if not fv_s:
                                return "📄 Sin vencimiento"
                            try:
                                diff = (date.fromisoformat(fv_s[:10]) - hoy_d).days
                                if diff < 0:
                                    return "🔴 Vencido"
                                if diff <= 30:
                                    return f"⚠️ Vence en {diff} d"
                                return "✅ Vigente"
                            except ValueError:
                                return "📄 Registrado"

                        docs_emp["Vigencia"] = docs_emp["fecha_vencimiento"].apply(_estado_vig_doc)
                        docs_emp["Cargado"] = docs_emp["fecha_carga"].apply(formatear_fecha_hora_legible)
                        st.dataframe(
                            docs_emp[
                                ["tipo_documento", "titulo", "fecha_emision", "fecha_vencimiento", "Vigencia", "archivo_nombre", "Cargado", "notas"]
                            ].rename(
                                columns={
                                    "tipo_documento": "Tipo",
                                    "titulo": "Documento",
                                    "fecha_emision": "Emisión",
                                    "fecha_vencimiento": "Vencimiento",
                                    "archivo_nombre": "Archivo",
                                    "notas": "Notas",
                                }
                            ),
                            use_container_width=True,
                            hide_index=True,
                        )

                        sel_doc_id = st.selectbox(
                            "Consultar o descargar documento",
                            docs_emp["id"].tolist(),
                            format_func=lambda did: (
                                f"[{docs_emp.loc[docs_emp['id'] == did, 'tipo_documento'].values[0]}] "
                                f"{docs_emp.loc[docs_emp['id'] == did, 'titulo'].values[0]}"
                            ),
                            key=f"hr_doc_dl_sel_{emp_exp_id}",
                        )
                        doc_obj = docs_emp.loc[docs_emp["id"] == sel_doc_id].iloc[0]
                        ruta_d = doc_obj["archivo_ruta"]
                        cdl1, cdl2 = st.columns([2.2, 1.0], vertical_alignment="center")
                        if ruta_d and os.path.exists(ruta_d):
                            with open(ruta_d, "rb") as fb:
                                bytes_d = fb.read()
                            ext_d = os.path.splitext(ruta_d)[1].lower()
                            mime_d = "application/pdf" if ext_d == ".pdf" else ("image/png" if ext_d == ".png" else "image/jpeg")
                            cdl1.download_button(
                                label=f"⬇️ Descargar {doc_obj['archivo_nombre']}",
                                data=bytes_d,
                                file_name=doc_obj["archivo_nombre"],
                                mime=mime_d,
                                type="primary",
                                use_container_width=True,
                            )
                            if ext_d in (".jpg", ".jpeg", ".png"):
                                if st.checkbox("👁️ Previsualizar imagen", value=False, key=f"hr_prev_doc_{sel_doc_id}"):
                                    st.image(bytes_d, caption=doc_obj["titulo"], width=420)
                        else:
                            cdl1.warning("El archivo físico no se encuentra en la carpeta data/documentos_empleados.")

                        if puede_gestionar_rrhh:
                            if cdl2.button("🗑️ Eliminar documento", key=f"hr_del_doc_{sel_doc_id}", use_container_width=True):
                                eliminar_documento_empleado(int(sel_doc_id))
                                st.success("Documento eliminado.")
                                st.rerun()

                    if puede_gestionar_rrhh:
                        st.markdown("**📤 Subir Nuevo Documento al Expediente**")
                        with st.container(border=True):
                            _mostrar_aviso_form("form_upload_doc")
                            _r_form_upload_doc = _form_rev("form_upload_doc")
                            with st.form(f"form_upload_doc_{emp_exp_id}_{_r_form_upload_doc}"):
                                ud1, ud2 = st.columns(2)
                                doc_tipo = ud1.selectbox("Tipo de documento *", TIPOS_DOCUMENTO_RRHH)
                                doc_tit = ud2.text_input("Título / Descripción *", placeholder="Ej. Contrato laboral 2026, Cédula frontal y reverso...")
                                ud3, ud4, ud5 = st.columns([1.0, 1.0, 0.8], vertical_alignment="bottom")
                                doc_f_emi = ud3.date_input("Fecha emisión", value=hoy_d)
                                doc_tiene_venc = ud5.checkbox("Tiene vencimiento", value=False)
                                doc_f_venc = ud4.date_input("Fecha vencimiento", value=hoy_d + timedelta(days=365))
                                doc_file = st.file_uploader("Archivo (PDF, JPG o PNG) *", type=["pdf", "jpg", "jpeg", "png"])
                                doc_notas = st.text_input("Notas adicionales (opcional)")
                                if st.form_submit_button("📤 Cargar Documento", type="primary", use_container_width=True):
                                    ok_d, msg_d = guardar_documento_empleado(
                                        empleado_id=int(emp_exp_id),
                                        tipo_documento=doc_tipo,
                                        titulo=doc_tit,
                                        fecha_emision=doc_f_emi.isoformat(),
                                        fecha_vencimiento=doc_f_venc.isoformat() if doc_tiene_venc else "",
                                        file_bytes=doc_file.getvalue() if doc_file else b"",
                                        nombre_archivo=doc_file.name if doc_file else "",
                                        notas=doc_notas,
                                        subido_por=usuario_actual["username"],
                                    )
                                    if ok_d:
                                        _reset_form_y_avisar("form_upload_doc", msg_d)
                                        st.rerun()
                                    else:
                                        st.error(msg_d)

                # --- TAB 3: HISTORIAL SALARIAL Y DE PUESTOS ---
                with t_sal:
                    hs_emp = hist_sal_all_df[hist_sal_all_df["empleado_id"] == emp_exp_id].copy() if not hist_sal_all_df.empty else pd.DataFrame()
                    if hs_emp.empty:
                        st.info("No hay movimientos salariales ni de puesto registrados todavía.")
                    else:
                        hs_v = hs_emp.copy()
                        hs_v["Tarifa Ant."] = hs_v["tarifa_anterior"].apply(lambda x: f"{fmt_mon(x)}/h" if pd.notna(x) else "—")
                        hs_v["Tarifa Nueva"] = hs_v["tarifa_nueva"].apply(lambda x: f"{fmt_mon(x)}/h" if pd.notna(x) else "—")
                        st.dataframe(
                            hs_v[
                                [
                                    "fecha_cambio", "tipo_evento", "Tarifa Ant.", "Tarifa Nueva",
                                    "cargo_nuevo", "puesto_nuevo", "tipo_contrato", "motivo", "registrado_por",
                                ]
                            ].rename(
                                columns={
                                    "fecha_cambio": "Fecha",
                                    "tipo_evento": "Evento",
                                    "cargo_nuevo": "Cargo",
                                    "puesto_nuevo": "Puesto",
                                    "tipo_contrato": "Contrato",
                                    "motivo": "Motivo",
                                    "registrado_por": "Registrado por",
                                }
                            ),
                            use_container_width=True,
                            hide_index=True,
                        )

                    if puede_gestionar_rrhh and int(er["activo"]) == 1:
                        st.markdown("**➕ Registrar Aumento Salarial, Cambio de Puesto o Renovación de Contrato**")
                        with st.container(border=True):
                            _mostrar_aviso_form("form_cambio_sal")
                            _r_form_cambio_sal = _form_rev("form_cambio_sal")
                            with st.form(f"form_cambio_sal_{emp_exp_id}_{_r_form_cambio_sal}"):
                                cs1, cs2, cs3 = st.columns(3)
                                ev_tipo = cs1.selectbox(
                                    "Tipo de movimiento",
                                    ["Aumento / Ajuste salarial", "Cambio de puesto", "Cambio de contrato", "Ajuste salarial y cambio de puesto"],
                                )
                                ev_fecha = cs2.date_input("Fecha efectiva", value=hoy_d)
                                ev_tar_mon = cs3.number_input(
                                    f"Nueva tarifa ({moneda_sim}/h)",
                                    min_value=0.5,
                                    max_value=50000.0,
                                    value=max(0.5, conv(float(er["tarifa_hora_base"]))),
                                    step=0.25,
                                )
                                cs4, cs5, cs6 = st.columns(3)
                                ev_cargo = cs4.text_input("Cargo", value=str(er["cargo"]))
                                p_opts_cs = [None] + puestos_df["id"].tolist()
                                p_cur_cs = int(er["puesto_asignado_id"]) if pd.notna(er.get("puesto_asignado_id")) else None
                                ev_puesto = cs5.selectbox(
                                    "Puesto asignado",
                                    p_opts_cs,
                                    index=p_opts_cs.index(p_cur_cs) if p_cur_cs in p_opts_cs else 0,
                                    format_func=lambda x: "Sin puesto fijo" if x is None else (
                                        f"[{puestos_df.loc[puestos_df['id'] == x, 'localidad'].values[0]}] "
                                        f"{puestos_df.loc[puestos_df['id'] == x, 'nombre'].values[0]}"
                                    ),
                                )
                                ev_con = cs6.selectbox(
                                    "Tipo de contrato",
                                    TIPOS_CONTRATO,
                                    index=TIPOS_CONTRATO.index(er["tipo_contrato"]) if er["tipo_contrato"] in TIPOS_CONTRATO else 0,
                                )
                                ev_mot = st.text_input("Motivo / Justificación *", placeholder="Ej. Revisión anual por desempeño, traslado a Garita Norte...")
                                if st.form_submit_button("💾 Registrar en Historial", type="primary", use_container_width=True):
                                    ok_cs, msg_cs = registrar_cambio_salario_puesto(
                                        empleado_id=int(emp_exp_id),
                                        fecha_cambio=ev_fecha,
                                        tipo_evento=ev_tipo,
                                        nueva_tarifa_eur=round(ev_tar_mon / moneda_tasa, 4),
                                        nuevo_cargo=ev_cargo,
                                        nuevo_puesto_id=ev_puesto,
                                        nuevo_contrato=ev_con,
                                        motivo=ev_mot,
                                        registrado_por=usuario_actual["username"],
                                    )
                                    if ok_cs:
                                        _reset_form_y_avisar("form_cambio_sal", msg_cs)
                                        st.rerun()
                                    else:
                                        st.error(msg_cs)

                # --- TAB 4: ASISTENCIAS, PAGOS Y HERRAMIENTAS (Integrado sin duplicar) ---
                with t_asist:
                    f_emp_h = fichajes_df[fichajes_df["empleado_id"] == emp_exp_id].copy() if not fichajes_df.empty else pd.DataFrame()
                    f_cer_h = f_emp_h[f_emp_h["estado"] == "CERRADO"] if not f_emp_h.empty else pd.DataFrame()
                    h_tot_e = float(f_cer_h["horas_ordinarias"].sum() + f_cer_h["horas_extra"].sum()) if not f_cer_h.empty else 0.0
                    pag_tot_e = float(f_cer_h["coste_laboral"].sum()) if not f_cer_h.empty else 0.0
                    herr_emp_h = asig_herr_all_df[asig_herr_all_df["empleado_id"] == emp_exp_id].copy() if not asig_herr_all_df.empty else pd.DataFrame()

                    ka1, ka2, ka3, ka4 = st.columns(4)
                    ka1.metric("Turnos Registrados", len(f_emp_h))
                    ka2.metric("Horas Acumuladas", f"{h_tot_e:.1f} h")
                    ka3.metric("Total Devengado", fmt_mon(pag_tot_e))
                    ka4.metric("Herramientas en Custodia", int(herr_emp_h["cantidad"].sum()) if not herr_emp_h.empty else 0)

                    st.markdown("**⏱️ Historial de Asistencias y Pagos**")
                    if f_emp_h.empty:
                        st.info("Este empleado no tiene fichajes registrados.")
                    else:
                        f_show_e = f_emp_h.head(20).copy()
                        f_show_e["Pago Total"] = f_show_e["coste_laboral"].apply(fmt_mon)
                        st.dataframe(
                            f_show_e[["entrada", "salida", "localidad", "puesto", "horas_ordinarias", "horas_extra", "Pago Total", "estado"]].rename(
                                columns={
                                    "entrada": "Entrada",
                                    "salida": "Salida",
                                    "localidad": "Localidad",
                                    "puesto": "Puesto",
                                    "horas_ordinarias": "H. Ord.",
                                    "horas_extra": "H. Extra",
                                    "estado": "Estado",
                                }
                            ),
                            use_container_width=True,
                            hide_index=True,
                        )

                    st.markdown("**🧰 Herramientas Asignadas Actualmente**")
                    if herr_emp_h.empty:
                        st.caption("Sin herramientas asignadas actualmente.")
                    else:
                        st.dataframe(
                            herr_emp_h[["codigo", "nombre", "categoria", "cantidad", "fecha_asignacion"]].rename(
                                columns={
                                    "codigo": "Código",
                                    "nombre": "Herramienta",
                                    "categoria": "Categoría",
                                    "cantidad": "Cantidad",
                                    "fecha_asignacion": "Fecha Entrega",
                                }
                            ),
                            use_container_width=True,
                            hide_index=True,
                        )

                # --- TAB 5: AMONESTACIONES, PERMISOS E INCIDENCIAS (Integrado sin duplicar) ---
                with t_hist:
                    fl_emp = faltas_df[faltas_df["empleado_id"] == emp_exp_id].copy() if not faltas_df.empty else pd.DataFrame()
                    pa_emp = perm_all_df[perm_all_df["empleado_id"] == emp_exp_id].copy() if not perm_all_df.empty else pd.DataFrame()
                    inc_all_hr = cargar_incidencias_puesto()
                    inc_emp = inc_all_hr[inc_all_hr["empleado_id"] == emp_exp_id].copy() if not inc_all_hr.empty else pd.DataFrame()

                    st.markdown(f"**⚖️ Amonestaciones y Llamados de Atención ({len(fl_emp)})**")
                    if fl_emp.empty:
                        st.caption("Sin amonestaciones registradas.")
                    else:
                        fl_v = fl_emp.copy()
                        fl_v["Fecha"] = fl_v["fecha"].apply(formatear_fecha_hora_legible)
                        fl_v["Medida"] = fl_v.get("medida_adoptada", pd.Series("—", index=fl_v.index)).fillna("Pendiente")
                        fl_v["Estado"] = fl_v.get("estado_seguimiento", pd.Series("ABIERTA", index=fl_v.index)).fillna("ABIERTA").map(ETIQUETAS_ESTADO_DISC).fillna("🔴 Abierta")
                        fl_v["Supervisor"] = fl_v.get("supervisor_reporta", pd.Series("Supervisión", index=fl_v.index)).fillna("Supervisión")
                        st.dataframe(
                            fl_v[["Fecha", "puesto", "tipo", "gravedad", "Medida", "Estado", "Supervisor", "descripcion"]].rename(
                                columns={"puesto": "Servicio / Puesto", "tipo": "Incidencia", "gravedad": "Gravedad", "descripcion": "Descripción"}
                            ),
                            use_container_width=True,
                            hide_index=True,
                        )
                    if permisos.get("control_disciplinario", False):
                        if st.button("⚖️ Abrir Historial Disciplinario Completo del Empleado", key=f"hr_go_disc_{emp_exp_id}"):
                            st.session_state["modulo_key"] = "control_disciplinario"
                            st.session_state["disc_subvista"] = "historial"
                            st.session_state["disc_hist_emp_id"] = int(emp_exp_id)
                            st.rerun()

                    st.markdown(f"**📅 Vacaciones, Permisos y Ausencias ({len(pa_emp)})**")
                    if pa_emp.empty:
                        st.caption("Sin vacaciones, permisos ni ausencias registradas.")
                    else:
                        st.dataframe(
                            pa_emp[["tipo_permiso", "fecha_inicio", "fecha_fin", "dias_totales", "estado", "motivo"]].rename(
                                columns={
                                    "tipo_permiso": "Tipo",
                                    "fecha_inicio": "Desde",
                                    "fecha_fin": "Hasta",
                                    "dias_totales": "Días",
                                    "estado": "Estado",
                                    "motivo": "Motivo",
                                }
                            ),
                            use_container_width=True,
                            hide_index=True,
                        )

                    st.markdown(f"**🚨 Incidencias Reportadas en Puesto ({len(inc_emp)})**")
                    if inc_emp.empty:
                        st.caption("Sin incidencias reportadas.")
                    else:
                        inc_v = inc_emp.copy()
                        inc_v["Fecha"] = inc_v["fecha_incidencia"].apply(formatear_fecha_hora_legible)
                        st.dataframe(
                            inc_v[["Fecha", "puesto_nombre", "categoria", "gravedad", "titulo", "estado"]].rename(
                                columns={
                                    "puesto_nombre": "Puesto",
                                    "categoria": "Categoría",
                                    "gravedad": "Gravedad",
                                    "titulo": "Resumen",
                                    "estado": "Estado",
                                }
                            ),
                            use_container_width=True,
                            hide_index=True,
                        )

    # ==========================================================================
    # VISTA 3: ALTA DE NUEVO EMPLEADO (Solo ADMIN, ADMIN_INTERNO, SUPERVISOR)
    # ==========================================================================
    elif vista_hr == "alta" and puede_gestionar_rrhh:
        st.subheader("➕ Alta de Nuevo Empleado y Expediente Inicial")
        sig_num_emp = len(emps_all_df) + 1
        cod_sug_emp = f"VIG-{sig_num_emp:03d}"

        with st.container(border=True):
            _mostrar_aviso_form("form_alta_empleado_rrhh")
            _r_form_alta_empleado_rrhh = _form_rev("form_alta_empleado_rrhh")
            with st.form(f"form_alta_empleado_rrhh_{_r_form_alta_empleado_rrhh}"):
                st.markdown("**1. Datos Personales y Contacto**")
                a1, a2, a3, a4 = st.columns([0.85, 1.4, 1.0, 1.0])
                in_cod = a1.text_input("Código *", value=cod_sug_emp)
                in_nom = a2.text_input("Nombre completo *", placeholder="Ej. Luis Fernández")
                in_ced = a3.text_input("Cédula / DNI", placeholder="Ej. 001-1234567-8")
                in_tel = a4.text_input("Teléfono", placeholder="Ej. +18095550123")

                a5, a6, a7 = st.columns([1.4, 1.0, 1.0])
                in_dir = a5.text_input("Dirección", placeholder="Calle, sector y ciudad")
                in_em_nom = a6.text_input("Contacto de emergencia", placeholder="Nombre familiar")
                in_em_tel = a7.text_input("Teléfono emergencia", placeholder="Teléfono contacto")

                st.markdown("**2. Datos Bancarios**")
                ab1, ab2, ab3 = st.columns([1.1, 1.5, 0.9])
                in_bnc = ab1.text_input("Banco", placeholder="Ej. Banreservas, Banco Popular...")
                in_cta = ab2.text_input("Número de cuenta / IBAN", placeholder="Número de cuenta para nómina")
                in_tcta = ab3.selectbox("Tipo de cuenta", ["Corriente", "Ahorro", "Nómina", "Otro"])

                st.markdown("**3. Contrato, Puesto y Acceso**")
                ac1, ac2, ac3, ac4 = st.columns(4)
                in_cargo = ac1.text_input("Cargo", value="Vigilante de Seguridad")
                p_opts_new = [None] + puestos_df["id"].tolist()
                in_puesto = ac2.selectbox(
                    "Puesto asignado",
                    p_opts_new,
                    format_func=lambda x: "Sin puesto fijo" if x is None else (
                        f"[{puestos_df.loc[puestos_df['id'] == x, 'localidad'].values[0]}] "
                        f"{puestos_df.loc[puestos_df['id'] == x, 'nombre'].values[0]}"
                    ),
                )
                in_con = ac3.selectbox("Tipo de contrato *", TIPOS_CONTRATO)
                in_fi = ac4.date_input("Fecha de ingreso *", value=hoy_d)

                ac5, ac6, ac7 = st.columns(3)
                in_tar_mon = ac5.number_input(
                    f"Tarifa base ({moneda_sim}/h) *",
                    min_value=0.5,
                    max_value=50000.0,
                    value=max(0.5, conv(10.50)),
                    step=0.25,
                )
                in_rfid = ac6.text_input("Tarjeta / Token RFID (opcional)", placeholder=f"Ej. RFID-A1B2C3{sig_num_emp:02d}")
                in_dist = ac7.number_input("Distancia domicilio (km)", min_value=0.5, max_value=200.0, value=10.0, step=0.5)
                in_notas = st.text_input("Notas iniciales RRHH (opcional)")

                st.divider()
                uc1, uc2 = st.columns([1.6, 1.0], vertical_alignment="bottom")
                crear_cta_portal = uc1.checkbox(
                    "Crear también usuario automático del Portal del Vigilante (formato N.Apellido)",
                    value=True,
                )
                pwd_cta_portal = uc2.text_input("Contraseña inicial del portal", value="vig123", type="password")

                if st.form_submit_button("💾 Guardar Nuevo Empleado", type="primary", use_container_width=True):
                    ok_new, msg_new, nuevo_emp_id = crear_empleado_rrhh(
                        codigo=in_cod,
                        nombre=in_nom,
                        cedula=in_ced,
                        telefono=in_tel,
                        direccion=in_dir,
                        contacto_emergencia_nombre=in_em_nom,
                        contacto_emergencia_tel=in_em_tel,
                        banco_nombre=in_bnc,
                        cuenta_bancaria=in_cta,
                        tipo_cuenta_bancaria=in_tcta,
                        cargo=in_cargo,
                        puesto_asignado_id=in_puesto,
                        tipo_contrato=in_con,
                        fecha_ingreso=in_fi,
                        tarifa_hora_base_eur=round(in_tar_mon / moneda_tasa, 4),
                        uid_rfid=in_rfid,
                        distancia_domicilio_km=in_dist,
                        notas_rrhh=in_notas,
                        registrado_por=usuario_actual["username"],
                    )
                    if ok_new:
                        msg_extra = ""
                        if crear_cta_portal and nuevo_emp_id is not None:
                            u_gen = generar_username_sugerido(in_nom)
                            loc_emp = "Todas"
                            if in_puesto is not None:
                                loc_emp = str(puestos_df.loc[puestos_df["id"] == in_puesto, "localidad"].values[0])
                            ok_u, msg_u = crear_usuario(
                                username=u_gen,
                                password=pwd_cta_portal or "vig123",
                                nombre_completo=in_nom,
                                rol="EMPLEADO",
                                empleado_id=nuevo_emp_id,
                                localidad_asignada=loc_emp,
                            )
                            msg_extra = f" Cuenta creada: @{u_gen}." if ok_u else f" (Aviso usuario: {msg_u})"
                        st.session_state["rrhh_emp_sel_id"] = int(nuevo_emp_id)
                        st.session_state["rrhh_vista"] = "expediente"
                        _reset_form_y_avisar("form_alta_empleado_rrhh", msg_new + msg_extra)
                        st.rerun()
                    else:
                        st.error(msg_new)

    # ==========================================================================
    # VISTA 4: BAJAS, ESTADOS Y REACTIVACIONES (SIN PERDER HISTORIAL)
    # ==========================================================================
    elif vista_hr == "bajas" and puede_gestionar_rrhh:
        st.subheader("1. Cambiar Estado o Desactivar Empleado (Conservando Historial)")
        with st.container(border=True):
            if activos_df.empty:
                st.info("No hay empleados activos para gestionar.")
            else:
                cb1, cb2 = st.columns([1.6, 1.1])
                b_emp_id = cb1.selectbox(
                    "Empleado activo",
                    activos_df["id"].tolist(),
                    format_func=lambda eid: (
                        f"{activos_df.loc[activos_df['id'] == eid, 'codigo'].values[0]} — "
                        f"{activos_df.loc[activos_df['id'] == eid, 'nombre'].values[0]} "
                        f"({activos_df.loc[activos_df['id'] == eid, 'estado_laboral'].values[0]})"
                    ),
                    key="hr_baja_emp_sel",
                )
                b_emp_row = activos_df.loc[activos_df["id"] == b_emp_id].iloc[0]
                idx_st_cur = ESTADOS_LABORALES.index(b_emp_row["estado_laboral"]) if b_emp_row["estado_laboral"] in ESTADOS_LABORALES else 0
                b_nuevo_est = cb2.selectbox("Nuevo estado laboral", ESTADOS_LABORALES, index=idx_st_cur, key="hr_baja_nuevo_est")

                # Alertas preventivas automáticas si se selecciona Desvinculado
                if b_nuevo_est == "Desvinculado":
                    herr_pend_b = asig_herr_all_df[asig_herr_all_df["empleado_id"] == b_emp_id] if not asig_herr_all_df.empty else pd.DataFrame()
                    turn_ab_b = fichajes_df[(fichajes_df["empleado_id"] == b_emp_id) & (fichajes_df["estado"] == "ABIERTO")] if not fichajes_df.empty else pd.DataFrame()
                    if not herr_pend_b.empty:
                        res_h_b = ", ".join(f"{r['nombre']} (x{int(r['cantidad'])})" for _, r in herr_pend_b.iterrows())
                        st.warning(f"⚠️ **Herramientas pendientes de devolución:** {res_h_b}. Recuerda devolverlas en Control de Herramientas.")
                    if not turn_ab_b.empty:
                        st.warning(f"⚠️ Este empleado tiene **{len(turn_ab_b)} turno(s) abierto(s)** actualmente en el Monitor de Garitas.")
                    st.info(
                        "🔒 Al confirmar la desvinculación, el empleado pasará a **Desvinculado** y su acceso al portal quedará bloqueado, "
                        "pero se conservarán intactas todas sus asistencias, pagos, faltas, documentos e incidencias."
                    )

                cb3, cb4 = st.columns(2)
                b_fecha = cb3.date_input(
                    "Fecha de salida / efectiva",
                    value=hoy_d,
                    key="hr_baja_fecha",
                )
                if b_nuevo_est == "Desvinculado":
                    b_motivo_sel = cb4.selectbox("Motivo de salida *", MOTIVOS_SALIDA_RRHH, key="hr_baja_mot_sel")
                    b_obs = st.text_input("Detalle adicional de la salida (opcional)", placeholder="Ej. Entregó uniforme y llaves en almacén.", key="hr_baja_obs")
                    b_motivo_final = f"{b_motivo_sel} — {b_obs.strip()}" if b_obs.strip() else b_motivo_sel
                    b_desact_usr = st.checkbox("Desactivar también su cuenta de acceso al portal", value=True, key="hr_baja_desact_u")
                else:
                    b_motivo_final = cb4.text_input("Motivo / Observación", placeholder="Ej. Suspensión temporal, vacaciones programadas...", key="hr_baja_mot_txt")
                    b_desact_usr = False

                lbl_btn_baja = "🚪 Confirmar Desvinculación (Sin Borrar Historial)" if b_nuevo_est == "Desvinculado" else "💾 Aplicar Cambio de Estado"
                if st.button(lbl_btn_baja, key="hr_btn_exec_estado", type="primary", use_container_width=True):
                    ok_b, msg_b = cambiar_estado_empleado_rrhh(
                        empleado_id=int(b_emp_id),
                        nuevo_estado=b_nuevo_est,
                        fecha_evento=b_fecha,
                        motivo=b_motivo_final,
                        registrado_por=usuario_actual["username"],
                        desactivar_usuario=b_desact_usr,
                    )
                    if ok_b:
                        st.success(msg_b)
                        st.rerun()
                    else:
                        st.error(msg_b)

        st.subheader(f"2. Ex-Empleados Desvinculados ({len(desv_df)}) y Reingresos")
        with st.container(border=True):
            if desv_df.empty:
                st.success("No hay empleados desvinculados actualmente.")
            else:
                v_desv = desv_df.copy()
                st.dataframe(
                    v_desv[["codigo", "nombre", "cedula", "tipo_contrato", "fecha_ingreso", "fecha_salida", "motivo_salida"]].rename(
                        columns={
                            "codigo": "Código",
                            "nombre": "Nombre",
                            "cedula": "Cédula / DNI",
                            "tipo_contrato": "Último Contrato",
                            "fecha_ingreso": "Ingreso",
                            "fecha_salida": "Salida",
                            "motivo_salida": "Motivo de Salida",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

                st.markdown("**♻️ Consultar Expediente Histórico o Reactivar (Reingreso)**")
                cr1, cr2, cr3 = st.columns([1.5, 1.0, 1.0])
                r_emp_id = cr1.selectbox(
                    "Ex-empleado",
                    desv_df["id"].tolist(),
                    format_func=lambda eid: (
                        f"{desv_df.loc[desv_df['id'] == eid, 'codigo'].values[0]} — "
                        f"{desv_df.loc[desv_df['id'] == eid, 'nombre'].values[0]}"
                    ),
                    key="hr_reing_emp_sel",
                )
                r_emp_obj = desv_df.loc[desv_df["id"] == r_emp_id].iloc[0]
                r_con = cr2.selectbox(
                    "Contrato de reingreso",
                    TIPOS_CONTRATO,
                    index=TIPOS_CONTRATO.index(r_emp_obj["tipo_contrato"]) if r_emp_obj["tipo_contrato"] in TIPOS_CONTRATO else 0,
                    key="hr_reing_con",
                )
                r_tar_mon = cr3.number_input(
                    f"Tarifa reingreso ({moneda_sim}/h)",
                    min_value=0.5,
                    max_value=50000.0,
                    value=max(0.5, conv(float(r_emp_obj["tarifa_hora_base"]))),
                    step=0.25,
                    key="hr_reing_tar",
                )
                r_mot = st.text_input("Motivo del reingreso", value="Reingreso a plantilla activa", key="hr_reing_mot")
                r_act_u = st.checkbox("Reactivar también su usuario de acceso al portal (si existe)", value=True, key="hr_reing_act_u")

                rb1, rb2 = st.columns(2)
                if rb1.button("🗂️ Ver Expediente Histórico", key="hr_btn_ver_hist_ex", use_container_width=True):
                    st.session_state["rrhh_emp_sel_id"] = int(r_emp_id)
                    st.session_state["rrhh_vista"] = "expediente"
                    st.rerun()
                if rb2.button("♻️ Reactivar / Reingresar Empleado", key="hr_btn_react_ex", type="primary", use_container_width=True):
                    ok_r, msg_r = cambiar_estado_empleado_rrhh(
                        empleado_id=int(r_emp_id),
                        nuevo_estado="Activo",
                        fecha_evento=hoy_d,
                        motivo=r_mot,
                        registrado_por=usuario_actual["username"],
                        reactivar_usuario=r_act_u,
                        nuevo_contrato_reingreso=r_con,
                        nueva_tarifa_reingreso_eur=round(r_tar_mon / moneda_tasa, 4),
                    )
                    if ok_r:
                        st.success(msg_r)
                        st.rerun()
                    else:
                        st.error(msg_r)


elif modulo_key == "marcaje_movil":
    import calendar as _cal_mod
    import html as _html_att

    es_admin_asist = usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO")
    es_supervisor_asist = usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO", "SUPERVISOR")

    turnos_df = cargar_turnos_programados(solo_activos=True)
    solicitudes_cor_df = cargar_solicitudes_correccion_ponche()
    alertas_all_df = cargar_alertas_ausencia(solo_hoy=False)
    permisos_asist_df = cargar_permisos_ausencias()

    if "camara_entrada_activa" not in st.session_state:
        st.session_state["camara_entrada_activa"] = False
    if "att_mostrar_panel_ponche" not in st.session_state:
        st.session_state["att_mostrar_panel_ponche"] = False
    if "att_mostrar_form_corr" not in st.session_state:
        st.session_state["att_mostrar_form_corr"] = False

    # Determinar empleado activo en la barra superior
    if es_empleado:
        if not emp_id_usuario:
            st.error("Tu usuario no está vinculado a un perfil de vigilante.")
            st.stop()
        emp_att_id = int(emp_id_usuario)
    else:
        emp_ids_act = empleados_df["id"].tolist()
        if not emp_ids_act:
            st.info("No hay empleados activos registrados.")
            st.stop()
        if st.session_state.get("att_emp_sel_id") not in emp_ids_act:
            st.session_state["att_emp_sel_id"] = int(emp_ids_act[0])
        emp_att_id = int(st.session_state["att_emp_sel_id"])

    emp_att_row = empleados_df.loc[empleados_df["id"] == emp_att_id].iloc[0]

    # Turno abierto actual y pausa activa del empleado seleccionado
    abiertos_emp_att = fichajes_df[(fichajes_df["empleado_id"] == emp_att_id) & (fichajes_df["estado"] == "ABIERTO")]
    turno_abierto_act = abiertos_emp_att.iloc[0] if not abiertos_emp_att.empty else None
    desc_abierto_act = None
    min_desc_curso = 0
    if turno_abierto_act is not None:
        df_d_cur = cargar_descansos_fichajes([int(turno_abierto_act["id"])])
        if not df_d_cur.empty:
            min_desc_curso = int(df_d_cur["duracion_min"].sum())
            d_open = df_d_cur[df_d_cur["fin"].isna()]
            if not d_open.empty:
                desc_abierto_act = d_open.iloc[-1]

    turno_prog_hoy = obtener_turno_programado_empleado_fecha(emp_att_id, date.today())
    min_meta_hoy = (
        calcular_minutos_esperados_turno(turno_prog_hoy["hora_inicio"], turno_prog_hoy["hora_fin"])
        if turno_prog_hoy
        else int(round(jornada_std * 60))
    )

    if turno_abierto_act is not None:
        ent_ab_dt = datetime.fromisoformat(str(turno_abierto_act["entrada"]))
        transc_min = max(0, int((datetime.now() - ent_ab_dt).total_seconds() // 60))
        if desc_abierto_act is not None:
            d_ini_cur = datetime.fromisoformat(str(desc_abierto_act["inicio"]))
            transc_desc_actual = max(0, int((datetime.now() - d_ini_cur).total_seconds() // 60))
        else:
            transc_desc_actual = 0
        min_efectivo_hoy = max(0, transc_min - min_desc_curso - transc_desc_actual)
    else:
        f_hoy_cerr = fichajes_df[
            (fichajes_df["empleado_id"] == emp_att_id)
            & (fichajes_df["estado"] == "CERRADO")
            & (fichajes_df["entrada"].str.slice(0, 10) == date.today().isoformat())
        ]
        min_efectivo_hoy = int(round((f_hoy_cerr["horas_ordinarias"].sum() + f_hoy_cerr["horas_extra"].sum()) * 60)) if not f_hoy_cerr.empty else 0

    # ==========================================================================
    # CABECERA SUPERIOR ESTILO SESAME HR (Título + Contador + Pausa opcional + Entrada/Salida + Perfil)
    # ==========================================================================
    with st.container(border=True):
        if habilitar_descansos:
            h_c1, h_c2, h_c3, h_c4, h_c5 = st.columns([1.75, 1.35, 0.95, 1.05, 1.35], vertical_alignment="center")
        else:
            h_c1, h_c2, h_c4, h_c5 = st.columns([2.0, 1.45, 1.15, 1.45], vertical_alignment="center")
            h_c3 = None

        h_c1.markdown(
            "<div style='font-size:1.38rem; font-weight:800; color:#0f172a; line-height:1.15;'>"
            "⏱️ Asistencia y Ponche</div>"
            "<div style='font-size:0.78rem; color:#64748b;'>Entrada · Salida · GPS · Turnos · Alertas</div>",
            unsafe_allow_html=True,
        )

        est_timer_lbl = (
            "⏸️ En pausa"
            if (habilitar_descansos and desc_abierto_act is not None)
            else ("🟢 En turno" if turno_abierto_act is not None else "⚪ Sin turno abierto")
        )
        h_c2.markdown(
            f"<div class='att-timer-pill'><span>{formatear_hm_texto(min_efectivo_hoy)}</span>"
            f"<span class='att-timer-sub'>/ {formatear_hm_texto(min_meta_hoy)}</span></div>"
            f"<div style='font-size:0.74rem; color:#475569; margin-top:0.18rem; padding-left:0.35rem;'>{est_timer_lbl}</div>",
            unsafe_allow_html=True,
        )

        # Botón de Pausa / Descanso (solo visible cuando la opción está activada)
        if habilitar_descansos and h_c3 is not None:
            if turno_abierto_act is None:
                h_c3.button("⏸️ Pausa", key="att_btn_pause_dis", disabled=True, use_container_width=True)
            elif desc_abierto_act is None:
                if h_c3.button("⏸️ Pausa", key="att_btn_pause_start", use_container_width=True, help="Iniciar registro de descanso"):
                    ok_p, msg_p = iniciar_descanso_fichaje(int(turno_abierto_act["id"]), "Descanso")
                    if ok_p:
                        st.toast(msg_p)
                        st.rerun()
                    else:
                        st.warning(msg_p)
            else:
                if h_c3.button("▶️ Reanudar", key="att_btn_pause_end", type="primary", use_container_width=True, help="Finalizar descanso en curso"):
                    ok_p, msg_p = finalizar_descanso_fichaje(int(turno_abierto_act["id"]))
                    if ok_p:
                        st.toast(msg_p)
                        st.rerun()

        # Botón Entrada / Salida
        if turno_abierto_act is not None:
            if h_c4.button("🔴 Ponchar Salida", key="att_btn_clockout_top", type="primary", use_container_width=True):
                st.session_state["att_mostrar_panel_ponche"] = True
                st.rerun()
        else:
            if h_c4.button("🟢 Ponchar Entrada", key="att_btn_clockin_top", type="primary", use_container_width=True):
                st.session_state["att_mostrar_panel_ponche"] = True
                st.rerun()

        # Selector de empleado activo (Vigilante ve solo su perfil; Admin/Supervisor puede cambiar)
        if es_empleado:
            h_c5.markdown(
                f"<div style='text-align:right; font-weight:700; color:#0f172a; font-size:0.88rem;'>"
                f"🦺 {_html_att.escape(str(emp_att_row['nombre']))}</div>"
                f"<div style='text-align:right; color:#64748b; font-size:0.75rem;'><code>{_html_att.escape(str(emp_att_row['codigo']))}</code></div>",
                unsafe_allow_html=True,
            )
        else:
            emp_ids_act = empleados_df["id"].tolist()
            sel_e_top = h_c5.selectbox(
                "Empleado",
                emp_ids_act,
                index=emp_ids_act.index(emp_att_id),
                format_func=lambda eid: (
                    f"{empleados_df.loc[empleados_df['id'] == eid, 'codigo'].values[0]} — "
                    f"{empleados_df.loc[empleados_df['id'] == eid, 'nombre'].values[0]}"
                ),
                key="att_top_emp_box",
                label_visibility="collapsed",
            )
            if int(sel_e_top) != emp_att_id:
                st.session_state["att_emp_sel_id"] = int(sel_e_top)
                st.rerun()

    # ==========================================================================
    # PANEL DESPLEGABLE DE PONCHE EN VIVO (GPS + Geocerca + Puesto + QR + Selfie + Salida)
    # ==========================================================================
    if st.session_state.get("att_mostrar_panel_ponche"):
        with st.container(border=True):
            cp_hdr1, cp_hdr2 = st.columns([4.5, 0.8], vertical_alignment="center")
            if turno_abierto_act is None:
                cp_hdr1.markdown(f"### 🟢 Ponche de Entrada — {emp_att_row['nombre']} (`{emp_att_row['codigo']}`)")
            else:
                cp_hdr1.markdown(f"### 🔴 Ponche de Salida — {emp_att_row['nombre']} (`{emp_att_row['codigo']}`)")
            if cp_hdr2.button("✖ Cerrar", key="att_close_punch_panel", use_container_width=True):
                st.session_state["att_mostrar_panel_ponche"] = False
                st.session_state["camara_entrada_activa"] = False
                st.rerun()

            if turno_abierto_act is None:
                # Preseleccionar el puesto del turno programado hoy si existe
                puestos_ids_p = puestos_df["id"].tolist()
                idx_p_def = 0
                if turno_prog_hoy and int(turno_prog_hoy["puesto_id"]) in puestos_ids_p:
                    idx_p_def = puestos_ids_p.index(int(turno_prog_hoy["puesto_id"]))
                    st.caption(
                        f"🗓️ Turno programado hoy: **{turno_prog_hoy['hora_inicio']}–{turno_prog_hoy['hora_fin']}** "
                        f"en **[{turno_prog_hoy['localidad']}] {turno_prog_hoy['puesto_nombre']}** "
                        f"(tolerancia: {turno_prog_hoy['tolerancia_min']} min)."
                    )

                p_sel_in = st.selectbox(
                    "Puesto / Garita donde realiza el ponche",
                    puestos_ids_p,
                    index=idx_p_def,
                    format_func=lambda x: (
                        f"[{puestos_df.loc[puestos_df['id'] == x, 'localidad'].values[0]}] "
                        f"{puestos_df.loc[puestos_df['id'] == x, 'nombre'].values[0]}"
                    ),
                    key="att_in_puesto_sel",
                )
                puesto_row = puestos_df.loc[puestos_df["id"] == p_sel_in].iloc[0]

                modo_gps = st.radio(
                    "Ubicación GPS al realizar el ponche",
                    ["GPS real del navegador", "Simular en puesto (válido)", "Simular fuera de rango (+250 m)", "Manual"],
                    horizontal=True,
                    key="att_in_gps_modo",
                )

                lat_val = float(puesto_row["latitud"])
                lon_val = float(puesto_row["longitud"])
                gps_listo = True

                if modo_gps == "GPS real del navegador":
                    if not HAS_JS_EVAL:
                        st.warning("Instala `streamlit-js-eval` para activar el GPS real o elige simulación.")
                        gps_listo = False
                    else:
                        loc = get_geolocation()
                        if loc and "coords" in loc:
                            lat_val = float(loc["coords"]["latitude"])
                            lon_val = float(loc["coords"]["longitude"])
                            prec = loc["coords"].get("accuracy", 0)
                            st.info(f"GPS capturado: `{lat_val:.6f}, {lon_val:.6f}` (±{prec:.0f} m)")
                        else:
                            st.warning("Autoriza la ubicación en tu navegador o elige simulación.")
                            gps_listo = False
                elif modo_gps == "Simular en puesto (válido)":
                    lat_val = float(puesto_row["latitud"]) + 0.00012
                    lon_val = float(puesto_row["longitud"]) - 0.00008
                elif modo_gps == "Simular fuera de rango (+250 m)":
                    lat_val = float(puesto_row["latitud"]) + 0.00230
                    lon_val = float(puesto_row["longitud"]) + 0.00050
                else:
                    c_lt, c_ln = st.columns(2)
                    lat_val = c_lt.number_input("Latitud", value=float(puesto_row["latitud"]), format="%.6f", key="att_in_lat")
                    lon_val = c_ln.number_input("Longitud", value=float(puesto_row["longitud"]), format="%.6f", key="att_in_lon")

                c_qr, c_cam_b = st.columns([1.6, 1.0], vertical_alignment="bottom")
                qr_ingresado = c_qr.text_input("Código QR / Tag NFC del puesto", value=puesto_row["codigo_qr"], key="att_in_qr")
                btn_cam_txt = "📷 Activar cámara (Selfie)" if not st.session_state["camara_entrada_activa"] else "✖ Ocultar cámara"
                if c_cam_b.button(btn_cam_txt, key="btn_toggle_cam_entrada", use_container_width=True):
                    st.session_state["camara_entrada_activa"] = not st.session_state["camara_entrada_activa"]
                    st.rerun()

                foto_entrada_cam = None
                if st.session_state["camara_entrada_activa"]:
                    foto_entrada_cam = st.camera_input("Captura selfie de verificación", key="cam_entrada")

                if gps_listo:
                    dentro, distancia = validar_geocerca(
                        lat_val, lon_val, puesto_row["latitud"], puesto_row["longitud"], puesto_row["radio_metros"]
                    )
                    if dentro:
                        st.success(f"📍 Dentro de geocerca: {distancia} m (límite: {puesto_row['radio_metros']} m)")
                    else:
                        st.error(f"📍 Fuera de geocerca: {distancia} m (límite: {puesto_row['radio_metros']} m)")

                if st.button("✅ Confirmar Ponche de Entrada", key="btn_exec_ponche_entrada", type="primary", use_container_width=True):
                    if not gps_listo:
                        st.error("Primero autoriza la ubicación GPS o elige simulación.")
                    elif exigir_selfie and foto_entrada_cam is None:
                        st.error("La selfie obligatoria está activada en Configuración General.")
                    elif qr_ingresado.strip() != puesto_row["codigo_qr"]:
                        st.error("El código QR no corresponde al puesto seleccionado.")
                    else:
                        ahora_dt_in = datetime.now()
                        ahora_iso = ahora_dt_in.isoformat(timespec="seconds")
                        min_tard_in = 0
                        es_tard_in = False
                        tp_id_in = None
                        if turno_prog_hoy:
                            tp_id_in = int(turno_prog_hoy["id"])
                            min_tard_in, es_tard_in = calcular_tardanza_entrada(
                                ahora_dt_in,
                                turno_prog_hoy["hora_inicio"],
                                int(turno_prog_hoy.get("tolerancia_min") or tolerancia_ausencia_min),
                            )

                        ruta_foto = guardar_selfie(
                            foto_entrada_cam.getvalue() if foto_entrada_cam else None, "entrada", emp_att_id
                        )
                        conn = get_connection()
                        conn.execute(
                            """
                            INSERT INTO fichajes
                            (empleado_id, puesto_id, entrada, lat_entrada, lon_entrada, distancia_m,
                             en_geocerca, foto_entrada, origen_marcaje, modo_red,
                             minutos_descanso, minutos_tardanza, turno_programado_id, estado)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'APP_MOVIL', 'MOVIL_DATOS', 0, ?, ?, 'ABIERTO')
                            """,
                            (
                                emp_att_id, p_sel_in, ahora_iso, lat_val, lon_val, distancia,
                                int(dentro), ruta_foto, int(min_tard_in), tp_id_in,
                            ),
                        )
                        # Resolver cualquier alerta de ausencia activa de hoy para este empleado
                        conn.execute(
                            """
                            UPDATE alertas_ausencia_log
                            SET estado = 'ATENDIDA', atendida_por = 'Sistema (Ponche recibido)', fecha_atencion = ?
                            WHERE empleado_id = ? AND fecha = ? AND estado = 'ACTIVA'
                            """,
                            (ahora_iso, emp_att_id, ahora_dt_in.date().isoformat()),
                        )
                        falta_id = None
                        if not dentro:
                            desc = f"Ponche móvil de entrada a {distancia} m del puesto (máx. {puesto_row['radio_metros']} m)."
                            cod_geo_f = f"INC-LAB-{ahora_dt_in.strftime('%Y%m%d-%H%M%S')}"
                            cur_f = conn.execute(
                                """
                                INSERT INTO faltas_disciplinarias
                                (codigo, empleado_id, puesto_id, fecha, fecha_registro, tipo, gravedad, descripcion,
                                 notificado, supervisor_reporta, medida_adoptada, estado_seguimiento, actualizado_por, fecha_actualizacion)
                                VALUES (?, ?, ?, ?, ?, 'Marcaje fuera de geocerca', 'Grave', ?, 0, 'Sistema (Geocerca GPS)', 'Pendiente de definir', 'ABIERTA', 'Sistema (Geocerca GPS)', ?)
                                """,
                                (cod_geo_f, emp_att_id, p_sel_in, ahora_iso, ahora_iso, desc, ahora_iso),
                            )
                            falta_id = cur_f.lastrowid
                        conn.commit()
                        conn.close()
                        if falta_id is not None:
                            enviar_notificacion_telegram(
                                empleado_id=emp_att_id, empleado_nombre=emp_att_row["nombre"],
                                puesto_nombre=puesto_row["nombre"], tipo_falta="Marcaje fuera de geocerca",
                                gravedad="Grave", descripcion=desc, fecha_iso=ahora_iso,
                                chat_id=emp_att_row["telegram_chat_id"], falta_id=falta_id, bot_token=telegram_token,
                            )
                        st.session_state["camara_entrada_activa"] = False
                        st.session_state["att_mostrar_panel_ponche"] = False
                        aviso_tard = f" (⚠️ Tardanza registrada: +{min_tard_in} min)" if es_tard_in else ""
                        st.success(f"Ponche de entrada registrado a las {ahora_dt_in.strftime('%H:%M')}{aviso_tard}.")
                        st.rerun()

            else:
                # Ponche de Salida (con opción de hora real o cierre por duración para supervisión)
                ent_cur_dt = datetime.fromisoformat(str(turno_abierto_act["entrada"]))
                st.info(
                    f"📍 Puesto actual: **[{turno_abierto_act['localidad']}] {turno_abierto_act['puesto']}** · "
                    f"Entrada: **`{formatear_fecha_hora_legible(turno_abierto_act['entrada'])}`** · "
                    f"Tiempo transcurrido: **{formatear_hm_texto(min_efectivo_hoy)}**"
                    + (f" · Descansos: **{min_desc_curso} min**" if (habilitar_descansos or min_desc_curso > 0) else "")
                )

                co1, co2 = st.columns([1.3, 1.0])
                modo_cierre = co1.radio(
                    "Hora de salida",
                    ["Hora actual (en vivo)", "Especificar duración del turno (h)"] if es_supervisor_asist else ["Hora actual (en vivo)"],
                    horizontal=True,
                    key="att_out_modo",
                )
                horas_dur_sim = 8.0
                if modo_cierre == "Especificar duración del turno (h)":
                    horas_dur_sim = co2.number_input("Duración total (h)", min_value=0.5, max_value=24.0, value=float(jornada_std), step=0.5, key="att_out_dur")

                if st.button("🔴 Confirmar Ponche de Salida y Liquidar Turno", key="btn_exec_ponche_salida", type="primary", use_container_width=True):
                    if modo_cierre == "Especificar duración del turno (h)":
                        sal_dt_f = ent_cur_dt + timedelta(hours=float(horas_dur_sim))
                    else:
                        sal_dt_f = datetime.now()
                        if sal_dt_f <= ent_cur_dt:
                            sal_dt_f = ent_cur_dt + timedelta(minutes=1)
                    ok_s, res_s = cerrar_ponche_salida_completo(
                        fichaje_id=int(turno_abierto_act["id"]),
                        salida_dt=sal_dt_f,
                        jornada_estandar_h=jornada_std,
                        factor_hora_extra=factor_extra,
                        plus_nocturnidad=plus_noche,
                    )
                    if ok_s:
                        st.session_state["att_mostrar_panel_ponche"] = False
                        st.success(
                            f"Ponche de salida registrado ({sal_dt_f.strftime('%H:%M')}). "
                            f"Ord: {res_s['horas_ordinarias']:.1f}h · Extra: {res_s['horas_extra']:.1f}h · "
                            f"Noct: {res_s['horas_nocturnas']:.1f}h · Total: {fmt_mon(res_s['coste_laboral'])}."
                        )
                        st.rerun()
                    else:
                        st.error(res_s)

    # ==========================================================================
    # SUB-BARRA DE PERÍODO + INTERRUPTOR DE DESCANSOS (ADMIN) + BOTÓN SOLICITAR CORRECCIÓN
    # ==========================================================================
    hoy_att = date.today()
    if "att_anio" not in st.session_state:
        st.session_state["att_anio"] = hoy_att.year
    if "att_mes" not in st.session_state:
        st.session_state["att_mes"] = hoy_att.month

    sb1, sb2, sb3, sb4 = st.columns([1.25, 1.35, 1.05, 1.25], vertical_alignment="center")
    vista_periodo_att = sb3.selectbox(
        "Vista",
        ["Mensual", "Semanal", "Diario"],
        key="att_vista_periodo",
        label_visibility="collapsed",
    )

    with sb2:
        bn1, bn2, bn3 = st.columns([0.55, 1.9, 0.55], vertical_alignment="center")
        if bn1.button("◀", key="att_prev_mes", use_container_width=True):
            if st.session_state["att_mes"] == 1:
                st.session_state["att_mes"] = 12
                st.session_state["att_anio"] -= 1
            else:
                st.session_state["att_mes"] -= 1
            st.rerun()
        bn2.markdown(
            f"<div style='text-align:center; font-weight:800; color:#0f172a; font-size:0.95rem;'>"
            f"{MESES_LARGO_ES[st.session_state['att_mes']]} {st.session_state['att_anio']}</div>",
            unsafe_allow_html=True,
        )
        if bn3.button("▶", key="att_next_mes", use_container_width=True):
            if st.session_state["att_mes"] == 12:
                st.session_state["att_mes"] = 1
                st.session_state["att_anio"] += 1
            else:
                st.session_state["att_mes"] += 1
            st.rerun()

    # Rango de fechas según vista
    anio_sel = int(st.session_state["att_anio"])
    mes_sel = int(st.session_state["att_mes"])
    ult_dia_mes = _cal_mod.monthrange(anio_sel, mes_sel)[1]
    if vista_periodo_att == "Mensual":
        per_ini = date(anio_sel, mes_sel, 1)
        per_fin = date(anio_sel, mes_sel, ult_dia_mes)
    elif vista_periodo_att == "Semanal":
        ref_sem = hoy_att if (hoy_att.year == anio_sel and hoy_att.month == mes_sel) else date(anio_sel, mes_sel, 1)
        per_ini = ref_sem - timedelta(days=ref_sem.weekday())
        per_fin = per_ini + timedelta(days=6)
    else:
        ref_dia = hoy_att if (hoy_att.year == anio_sel and hoy_att.month == mes_sel) else date(anio_sel, mes_sel, 1)
        per_ini = ref_dia
        per_fin = ref_dia

    # Calcular resumen trabajado vs esperado del empleado en el período
    fic_emp_per = fichajes_df[fichajes_df["empleado_id"] == emp_att_id].copy() if not fichajes_df.empty else pd.DataFrame()
    if not fic_emp_per.empty:
        fic_emp_per["_f_d"] = pd.to_datetime(fic_emp_per["entrada"], errors="coerce").dt.date
        fic_emp_per = fic_emp_per[(fic_emp_per["_f_d"] >= per_ini) & (fic_emp_per["_f_d"] <= per_fin)].copy()

    min_trab_per = 0
    if not fic_emp_per.empty:
        cerr_p = fic_emp_per[fic_emp_per["estado"] == "CERRADO"]
        min_trab_per = int(round((cerr_p["horas_ordinarias"].sum() + cerr_p["horas_extra"].sum()) * 60))
        if turno_abierto_act is not None and datetime.fromisoformat(str(turno_abierto_act["entrada"])).date() >= per_ini and datetime.fromisoformat(str(turno_abierto_act["entrada"])).date() <= per_fin:
            min_trab_per += min_efectivo_hoy

    turnos_emp_df = turnos_df[turnos_df["empleado_id"] == emp_att_id] if not turnos_df.empty else pd.DataFrame()
    min_esp_per = 0
    for off_p in range((per_fin - per_ini).days + 1):
        d_p = per_ini + timedelta(days=off_p)
        if not turnos_emp_df.empty:
            for _, tp_r in turnos_emp_df.iterrows():
                if turno_aplica_en_fecha(tp_r.to_dict(), d_p):
                    min_esp_per += calcular_minutos_esperados_turno(tp_r["hora_inicio"], tp_r["hora_fin"])
                    break
    if min_esp_per == 0:
        min_esp_per = int(round(jornada_std * 60 * max(1, min(20, (per_fin - per_ini).days + 1))))

    sb1.markdown(
        f"<div style='font-size:0.75rem; color:#64748b; font-weight:600;'>{vista_periodo_att} ({emp_att_row['codigo']})</div>"
        f"<div style='font-size:1.05rem; font-weight:800; color:#0f172a;'>"
        f"{formatear_hm(min_trab_per)} <span style='color:#64748b; font-weight:600;'>/ {formatear_hm(min_esp_per)} h</span></div>",
        unsafe_allow_html=True,
    )

    if sb4.button("📝 Solicitar corrección de ponche", key="att_btn_open_req_corr", use_container_width=True):
        st.session_state["att_mostrar_form_corr"] = not st.session_state["att_mostrar_form_corr"]
        st.rerun()

    # Interruptor rápido de 1 clic para activar/desactivar Registro de Descansos / Pausas (solo Admin / Admin Interno)
    if es_admin_asist:
        ctog1, ctog2 = st.columns([2.2, 2.0], vertical_alignment="center")
        nuevo_hab_desc = ctog1.toggle(
            "☕ Activar registro de descansos / pausas en el portal",
            value=habilitar_descansos,
            key="att_quick_toggle_descansos",
            help="Actívalo con un clic cuando decidas poner en marcha el control de pausas/descansos. Mientras esté desactivado, el botón Pausa permanece oculto.",
        )
        if nuevo_hab_desc != habilitar_descansos:
            guardar_habilitar_descansos(nuevo_hab_desc)
            st.rerun()
        ctog2.caption(
            f"Estado descansos: **{'Activado' if habilitar_descansos else 'Desactivado (en espera)'}** · "
            f"Tolerancia alerta ausencia: **{tolerancia_ausencia_min} min**"
        )

    # Formulario rápido de Solicitud de Corrección de Ponche (cuando se pulsa el botón superior)
    if st.session_state.get("att_mostrar_form_corr"):
        with st.container(border=True):
            cfh1, cfh2 = st.columns([4.4, 0.8], vertical_alignment="center")
            cfh1.markdown(f"**📝 Solicitar Corrección de Ponche — {emp_att_row['nombre']}** *(requiere autorización del Administrador)*")
            if cfh2.button("✖ Cerrar", key="att_close_corr_form", use_container_width=True):
                st.session_state["att_mostrar_form_corr"] = False
                st.rerun()

            _mostrar_aviso_form("form_solicitud_corr_ponche")
            _r_form_solicitud_corr_ponche = _form_rev("form_solicitud_corr_ponche")
            with st.form(f"form_solicitud_corr_ponche_{_r_form_solicitud_corr_ponche}"):
                fics_emp_all = fichajes_df[fichajes_df["empleado_id"] == emp_att_id].head(25) if not fichajes_df.empty else pd.DataFrame()
                opc_fic_cor = [None] + fics_emp_all["id"].tolist()
                fc_sel = st.selectbox(
                    "Ponche a corregir (o registra un ponche olvidado)",
                    opc_fic_cor,
                    format_func=lambda fid: "➕ Registrar ponche olvidado (sin registro previo)" if fid is None else (
                        f"#{fid} · {formatear_fecha_hora_legible(fics_emp_all.loc[fics_emp_all['id'] == fid, 'entrada'].values[0])} "
                        f"→ {formatear_fecha_hora_legible(fics_emp_all.loc[fics_emp_all['id'] == fid, 'salida'].values[0])} "
                        f"({fics_emp_all.loc[fics_emp_all['id'] == fid, 'puesto'].values[0]})"
                    ),
                )
                cc1, cc2 = st.columns(2)
                tipo_cor_sel = cc1.selectbox(
                    "Tipo de solicitud",
                    ["Corregir entrada/salida", "Ponche olvidado", "Ajustar descanso", "Cambiar puesto"],
                )
                puesto_cor_sel = cc2.selectbox(
                    "Puesto / Garita",
                    puestos_df["id"].tolist(),
                    format_func=lambda x: (
                        f"[{puestos_df.loc[puestos_df['id'] == x, 'localidad'].values[0]}] "
                        f"{puestos_df.loc[puestos_df['id'] == x, 'nombre'].values[0]}"
                    ),
                )
                cc3, cc4, cc5, cc6 = st.columns(4)
                f_cor_ent_d = cc3.date_input("Fecha entrada", value=hoy_att)
                f_cor_ent_t = cc4.time_input("Hora entrada", value=datetime.now().replace(hour=6, minute=0, second=0, microsecond=0).time())
                f_cor_sal_d = cc5.date_input("Fecha salida", value=hoy_att)
                f_cor_sal_t = cc6.time_input("Hora salida", value=datetime.now().replace(hour=18, minute=0, second=0, microsecond=0).time())
                desc_cor_m = st.number_input("Minutos de descanso (opcional)", min_value=0, max_value=240, value=0, step=5) if habilitar_descansos else 0
                mot_cor_txt = st.text_area("Motivo de la corrección *", placeholder="Ej. Olvidé pasar el token al salir del relevo de las 18:00...", height=80)

                if st.form_submit_button("📤 Enviar Solicitud al Administrador", type="primary", use_container_width=True):
                    ent_p_dt = datetime.combine(f_cor_ent_d, f_cor_ent_t)
                    sal_p_dt = datetime.combine(f_cor_sal_d, f_cor_sal_t)
                    ok_sc, msg_sc = crear_solicitud_correccion_ponche(
                        fichaje_id=fc_sel,
                        empleado_id=emp_att_id,
                        puesto_id=puesto_cor_sel,
                        tipo_solicitud=tipo_cor_sel,
                        entrada_propuesta_dt=ent_p_dt,
                        salida_propuesta_dt=sal_p_dt,
                        descanso_min_propuesto=int(desc_cor_m),
                        motivo=mot_cor_txt,
                        usuario_actor=usuario_actual,
                    )
                    if ok_sc:
                        st.session_state["att_mostrar_form_corr"] = False
                        _reset_form_y_avisar("form_solicitud_corr_ponche", msg_sc)
                        st.rerun()
                    else:
                        st.error(msg_sc)

    # ==========================================================================
    # SUB-NAVEGACIÓN DEL MÓDULO (Programática para abrir directo Alertas desde el banner)
    # ==========================================================================
    n_al_act = len(alertas_ausencia_activas) if es_supervisor_asist else 0
    pend_cor_df = solicitudes_cor_df[solicitudes_cor_df["estado"] == "PENDIENTE"] if not solicitudes_cor_df.empty else pd.DataFrame()
    if es_empleado:
        pend_cor_cnt = int((pend_cor_df["empleado_id"] == emp_att_id).sum()) if not pend_cor_df.empty else 0
        att_vistas = ["timeline", "correcciones"]
        att_etq = {
            "timeline": "📊 Ponches y Línea de Tiempo",
            "correcciones": f"✅ Mis Correcciones ({pend_cor_cnt})",
        }
    else:
        att_vistas = ["timeline", "alertas", "correcciones"]
        att_etq = {
            "timeline": "📊 Ponches y Línea de Tiempo",
            "alertas": f"🚨 Alertas y Tardanzas ({n_al_act})",
            "correcciones": f"✅ Correcciones ({len(pend_cor_df)})",
        }

    if st.session_state.get("att_subvista") not in att_vistas:
        st.session_state["att_subvista"] = "timeline"

    extra_nav_att = 1 if ((es_empleado and permisos.get("mi_portal_horas", False)) or (not es_empleado and permisos.get("control_operaciones", False))) else 0
    cols_nav_att = st.columns(len(att_vistas) + extra_nav_att, gap="small")
    for idx_av, av_k in enumerate(att_vistas):
        if cols_nav_att[idx_av].button(
            att_etq[av_k],
            key=f"att_subnav_{av_k}",
            type="primary" if st.session_state["att_subvista"] == av_k else "secondary",
            use_container_width=True,
        ):
            st.session_state["att_subvista"] = av_k
            st.rerun()
    if es_empleado and permisos.get("mi_portal_horas", False):
        if cols_nav_att[-1].button("💰 Mis Horas y Cobro", key="att_go_mis_horas_vig", use_container_width=True):
            st.session_state["modulo_key"] = "mi_portal_horas"
            st.rerun()
    elif (not es_empleado) and permisos.get("control_operaciones", False):
        if cols_nav_att[-1].button("🛰️ Programar Turnos (Operaciones)", key="att_go_ops_turnos", use_container_width=True):
            st.session_state["modulo_key"] = "control_operaciones"
            st.session_state["ops_subvista"] = "tablero"
            st.rerun()

    att_subvista = st.session_state["att_subvista"]

    # --------------------------------------------------------------------------
    # VISTA 1: PONCHES Y LÍNEA DE TIEMPO (Izq 68% Desktop Timeline + Der 32% Mobile Card)
    # --------------------------------------------------------------------------
    if att_subvista == "timeline":
        fic_ids_per = fic_emp_per["id"].astype(int).tolist() if not fic_emp_per.empty else []
        desc_per_df = cargar_descansos_fichajes(fic_ids_per) if fic_ids_per else pd.DataFrame()

        # Construir lista de días a mostrar en la línea de tiempo
        dias_lista = []
        n_dias_per = (per_fin - per_ini).days + 1
        for off in range(n_dias_per):
            d_i = per_ini + timedelta(days=off)
            if d_i <= hoy_att or vista_periodo_att != "Mensual":
                dias_lista.append(d_i)
        if not dias_lista:
            dias_lista = [per_ini]
        dias_lista = sorted(dias_lista, reverse=True)

        col_desk, col_mob = st.columns([2.05, 1.0], gap="large")

        with col_desk:
            rows_tl_html = []
            resumen_dias_map = {}

            for d_i in dias_lista[:16]:
                d_iso = d_i.isoformat()
                fics_d = []
                if not fic_emp_per.empty:
                    sub_fd = fic_emp_per[fic_emp_per["_f_d"] == d_i].sort_values("entrada")
                    fics_d = [r.to_dict() for _, r in sub_fd.iterrows()]

                tp_d = None
                if not turnos_emp_df.empty:
                    for _, tpr in turnos_emp_df.iterrows():
                        if turno_aplica_en_fecha(tpr.to_dict(), d_i):
                            tp_d = tpr.to_dict()
                            break

                min_esp_d = (
                    calcular_minutos_esperados_turno(tp_d["hora_inicio"], tp_d["hora_fin"])
                    if tp_d
                    else int(round(jornada_std * 60))
                )
                min_trab_d = 0
                for fr in fics_d:
                    if str(fr.get("estado")) == "CERRADO":
                        min_trab_d += int(round((float(fr.get("horas_ordinarias") or 0) + float(fr.get("horas_extra") or 0)) * 60))
                    elif d_i == hoy_att:
                        min_trab_d += min_efectivo_hoy

                segs = _segmentos_barra_dia(fics_d, desc_per_df, tp_d, habilitar_descansos)
                resumen_dias_map[d_iso] = {
                    "fecha": d_i,
                    "fics": fics_d,
                    "turno": tp_d,
                    "min_trab": min_trab_d,
                    "min_esp": min_esp_d if tp_d else 0,
                }

                # Si había turno programado y no hubo ponche, pintar marca roja suave si no tiene permiso aprobado
                if not segs and tp_d and d_i <= hoy_att:
                    tiene_perm_d = False
                    if not permisos_asist_df.empty:
                        ap_p = permisos_asist_df[
                            (permisos_asist_df["empleado_id"] == emp_att_id) & (permisos_asist_df["estado"] == "APROBADO")
                        ]
                        if not ap_p.empty:
                            ap_fi = pd.to_datetime(ap_p["fecha_inicio"], errors="coerce").dt.date
                            ap_ff = pd.to_datetime(ap_p["fecha_fin"], errors="coerce").dt.date
                            tiene_perm_d = bool(((ap_fi <= d_i) & (ap_ff >= d_i)).any())
                    if not tiene_perm_d and (d_i < hoy_att):
                        segs = [(25.0, 12.0, "att-seg-late", "Sin ponche registrado")]

                segs_html = "".join(
                    f"<div class='att-tl-seg {cls_s}' style='left:{lp:.2f}%; width:{wp:.2f}%;' title='{_html_att.escape(tip_s)}'></div>"
                    for lp, wp, cls_s, tip_s in segs
                )
                dia_lbl_s = f"{DIAS_LARGO_ES[d_i.weekday()][:3]} {d_i.day:02d}/{d_i.month:02d}"
                hrs_lbl_s = f"<b>{formatear_hm(min_trab_d)}</b> / {formatear_hm(min_esp_d if tp_d else 0)}"
                rows_tl_html.append(
                    f"<div class='att-tl-row'>"
                    f"<div class='att-tl-day'>{dia_lbl_s}</div>"
                    f"<div class='att-tl-hrs'>{hrs_lbl_s}</div>"
                    f"<div class='att-tl-track'>{segs_html}</div>"
                    f"</div>"
                )

            leyenda_desc = "<span>🟡 Descansos / Pausas</span>" if habilitar_descansos else ""
            html_tl_bloque = (
                '<div class="att-tl-wrap">'
                '<div class="att-tl-header">'
                '<div>Fecha</div><div>Horas</div>'
                '<div class="att-tl-axis">'
                '<span>00:00</span><span>04:00</span><span>08:00</span><span>12:00</span>'
                '<span>16:00</span><span>20:00</span><span>24:00</span>'
                '</div></div>'
                f"{''.join(rows_tl_html)}"
                '<div class="att-legend">'
                '<span>🟢 Turno normal diurno</span>'
                '<span>🟣 Turno normal nocturno</span>'
                '<span>🔵 Horas extra</span>'
                f'{leyenda_desc}'
                '<span>🔴 Tardanza / Sin ponche</span>'
                '</div></div>'
            )
            st.markdown(html_tl_bloque, unsafe_allow_html=True)

        # Panel derecho estilo tarjeta móvil (Balance del día + Desglose vertical con puntos de color)
        with col_mob:
            fechas_opts_mob = [d.isoformat() for d in dias_lista[:16]]
            # Preseleccionar el primer día que tenga fichajes si hoy está vacío
            idx_mob_def = 0
            for idx_m, f_iso_m in enumerate(fechas_opts_mob):
                if resumen_dias_map[f_iso_m]["fics"]:
                    idx_mob_def = idx_m
                    break

            dia_mob_iso = st.selectbox(
                "Detalle diario",
                fechas_opts_mob,
                index=idx_mob_def,
                format_func=lambda s: f"{DIAS_LARGO_ES[date.fromisoformat(s).weekday()]} {date.fromisoformat(s).strftime('%d/%m/%Y')}",
                key="att_mob_day_sel",
                label_visibility="collapsed",
            )
            info_m = resumen_dias_map[dia_mob_iso]
            d_obj_m = info_m["fecha"]
            bal_min_m = info_m["min_trab"] - info_m["min_esp"]
            bal_color = "#15803d" if bal_min_m >= 0 else "#dc2626"

            dots_html = []
            if not info_m["fics"]:
                dots_html.append(
                    "<div class='att-dot-row'><span><span class='att-dot' style='background:#cbd5e1;'></span>Sin ponches registrados este día</span><span>0h 00m</span></div>"
                )
            else:
                for fr in info_m["fics"]:
                    e_s = str(fr["entrada"])[11:16]
                    s_s = str(fr["salida"])[11:16] if (pd.notna(fr.get("salida")) and str(fr.get("salida")).strip()) else "En curso"
                    es_noc_m = _es_turno_nocturno_fichaje(fr, info_m["turno"])
                    dot_turno_col = "#7c3aed" if es_noc_m else "#10b981"
                    lbl_turno_m = "Turno normal nocturno" if es_noc_m else "Turno normal diurno"
                    h_ord_m = float(fr.get("horas_ordinarias") or 0.0)
                    h_ext_m = float(fr.get("horas_extra") or 0.0)
                    dur_ord_m = int(round(h_ord_m * 60)) if str(fr.get("estado")) == "CERRADO" else min_efectivo_hoy
                    geo_tag = "📍 GPS OK" if int(fr.get("en_geocerca") or 1) == 1 else f"⚠️ Fuera ({fr.get('distancia_m')} m)"
                    corr_tag = f" · ✏️ Corregido por {fr.get('corregido_por')}" if str(fr.get("corregido_por") or "").strip() else ""
                    dots_html.append(
                        f"<div class='att-dot-row'>"
                        f"<span><span class='att-dot' style='background:{dot_turno_col};'></span><b>{e_s}–{s_s}</b> · <span style='color:{dot_turno_col}; font-weight:700;'>{lbl_turno_m}</span><br>"
                        f"<small style='color:#64748b;'>{_html_att.escape(str(fr.get('puesto') or ''))} · {geo_tag}{_html_att.escape(corr_tag)}</small></span>"
                        f"<span style='font-weight:700; color:#0f172a;'>+{formatear_hm_texto(dur_ord_m)}</span>"
                        f"</div>"
                    )
                    if h_ext_m > 0:
                        dots_html.append(
                            f"<div class='att-dot-row'>"
                            f"<span><span class='att-dot' style='background:#2563eb;'></span>Horas extra (aparte)</span>"
                            f"<span style='color:#2563eb; font-weight:700;'>+{h_ext_m:.2f} h</span>"
                            f"</div>"
                        )
                    if float(fr.get("horas_nocturnas") or 0) > 0:
                        dots_html.append(
                            f"<div class='att-dot-row'>"
                            f"<span><span class='att-dot' style='background:#7c3aed;'></span>Tramo nocturno (22–06h)</span>"
                            f"<span style='color:#6d28d9; font-weight:700;'>{float(fr['horas_nocturnas']):.2f} h</span>"
                            f"</div>"
                        )
                    tard_f = int(fr.get("minutos_tardanza") or 0) if pd.notna(fr.get("minutos_tardanza")) else 0
                    if tard_f > 0:
                        dots_html.append(
                            f"<div class='att-dot-row'>"
                            f"<span><span class='att-dot' style='background:#f43f5e;'></span>Tardanza entrada</span>"
                            f"<span style='color:#e11d48; font-weight:700;'>+{tard_f} min</span>"
                            f"</div>"
                        )
                    if habilitar_descansos and not desc_per_df.empty:
                        d_sub = desc_per_df[desc_per_df["fichaje_id"] == int(fr["id"])]
                        for _, dsr in d_sub.iterrows():
                            di_s = str(dsr["inicio"])[11:16]
                            df_s = str(dsr["fin"])[11:16] if pd.notna(dsr.get("fin")) and str(dsr.get("fin")).strip() else "En curso"
                            dots_html.append(
                                f"<div class='att-dot-row'>"
                                f"<span><span class='att-dot' style='background:#fbbf24;'></span>☕ {di_s}–{df_s} ({_html_att.escape(str(dsr['tipo']))})</span>"
                                f"<span style='color:#b45309; font-weight:700;'>{int(dsr.get('duracion_min') or 0)} min</span>"
                                f"</div>"
                            )

            if info_m["turno"]:
                _tt_m = str(info_m["turno"].get("tipo_turno") or clasificar_tipo_turno(info_m["turno"]["hora_inicio"], info_m["turno"]["hora_fin"])).upper()
                _tt_ico = "🟣 Nocturno" if _tt_m == "NOCTURNO" else "🟢 Diurno"
                sched_txt = f"{_tt_ico} · {info_m['turno']['hora_inicio']}–{info_m['turno']['hora_fin']} · {info_m['turno']['puesto_nombre']}"
            else:
                sched_txt = "Sin turno fijo programado"
            html_mob_card = (
                '<div class="att-mobile-card">'
                '<div class="att-mobile-bal">'
                f"<div class='att-mobile-bal-lbl'>Balance del día ({d_obj_m.strftime('%d/%m/%Y')})</div>"
                f"<div class='att-mobile-bal-val' style='color:{bal_color};'>{formatear_balance_min(bal_min_m)}</div>"
                f"<div style='font-size:0.75rem; color:#64748b;'>Trabajado: <b>{formatear_hm_texto(info_m['min_trab'])}</b> · Programado: {formatear_hm_texto(info_m['min_esp'])}</div>"
                '</div>'
                f"<div style='font-size:0.76rem; color:#475569; margin-bottom:0.45rem;'>🗓️ <b>Horario:</b> {_html_att.escape(sched_txt)}</div>"
                f"{''.join(dots_html)}"
                '</div>'
            )
            st.markdown(html_mob_card, unsafe_allow_html=True)

        # Cierre rápido de turnos abiertos de la plantilla (para Supervisión / Admin)
        if es_supervisor_asist:
            abiertos_todos = fichajes_df[fichajes_df["estado"] == "ABIERTO"]
            if not abiertos_todos.empty:
                with st.expander(f"🟢 Turnos abiertos actualmente en plantilla ({len(abiertos_todos)}) — Cierre rápido", expanded=False):
                    for _, rab in abiertos_todos.iterrows():
                        with st.container(border=True):
                            c1_a, c2_a, c3_a = st.columns([2.3, 0.95, 1.05], vertical_alignment="center")
                            c1_a.markdown(
                                f"**{rab['empleado']}** · `[{rab['localidad']}]` {rab['puesto']}<br>"
                                f"<small>Entrada: `{formatear_fecha_hora_legible(rab['entrada'])}` · `{rab['origen_marcaje']}`</small>",
                                unsafe_allow_html=True,
                            )
                            h_q = c2_a.number_input("Horas", 0.5, 24.0, float(jornada_std), 0.5, key=f"att_qclose_h_{rab['id']}")
                            if c3_a.button("Cerrar turno", key=f"att_qclose_btn_{rab['id']}", type="primary", use_container_width=True):
                                ok_qc, res_qc = cerrar_ponche_salida_completo(
                                    fichaje_id=int(rab["id"]),
                                    salida_dt=datetime.fromisoformat(str(rab["entrada"])) + timedelta(hours=float(h_q)),
                                    jornada_estandar_h=jornada_std,
                                    factor_hora_extra=factor_extra,
                                    plus_nocturnidad=plus_noche,
                                )
                                if ok_qc:
                                    st.success(f"Turno cerrado: {fmt_mon(res_qc['coste_laboral'])}")
                                    st.rerun()

    # --------------------------------------------------------------------------
    # TAB 2: ALERTAS AUTOMÁTICAS DE AUSENCIA (+15 min), NO PRESENTADOS Y TARDANZAS
    # --------------------------------------------------------------------------
    elif att_subvista == "alertas" and es_supervisor_asist:
        if True:
            st.subheader("1. Alertas Automáticas de Ausencia de Hoy (Sin Ponche tras Tolerancia)")
            if not alertas_ausencia_activas:
                st.success("✅ Todos los puestos programados hasta esta hora están cubiertos o cuentan con permiso aprobado.")
            else:
                for al in alertas_ausencia_activas:
                    aid = int(al["id"])
                    with st.container(border=True):
                        ca1, ca2 = st.columns([2.6, 1.2], vertical_alignment="center")
                        ca1.markdown(
                            f"🚨 **{al['empleado_nombre']}** (`{al['empleado_codigo']}`) — "
                            f"📍 **[{al['localidad']}] {al['puesto_nombre']}**\n\n"
                            f"Entrada esperada: **`{al['hora_esperada']}`** (tolerancia `{al['tolerancia_min']} min`) · "
                            f"Detectada: `{formatear_fecha_hora_legible(al['detectada_en'])}` · "
                            f"Tel: `{al.get('empleado_telefono') or '—'}`"
                        )
                        tel_al = str(al.get("empleado_telefono") or "").strip()
                        if tel_al:
                            wa_msg_al = (
                                f"Hola {al['empleado_nombre']}, no hemos recibido tu ponche de entrada de las "
                                f"{al['hora_esperada']} en {al['puesto_nombre']}. Por favor confirma tu estado de inmediato."
                            )
                            ca2.link_button("📲 Contactar WhatsApp", construir_url_whatsapp_directo(tel_al, wa_msg_al), use_container_width=True)

                        ac1, ac2, ac3, ac4 = st.columns([2.1, 0.95, 0.95, 0.95], vertical_alignment="bottom")
                        nota_al = ac1.text_input("Nota de gestión / relevo", placeholder="Ej. Se asignó relevo / Confirmó retraso...", key=f"al_nota_{aid}")
                        if ac2.button("✅ Cubierta", key=f"al_ok_{aid}", type="primary", use_container_width=True):
                            actualizar_estado_alerta_ausencia(aid, "ATENDIDA", usuario_actual["nombre_completo"], nota_al or "Puesto cubierto / atendido")
                            st.rerun()
                        if ac3.button("📄 Justificada", key=f"al_jus_{aid}", use_container_width=True):
                            actualizar_estado_alerta_ausencia(aid, "JUSTIFICADA", usuario_actual["nombre_completo"], nota_al or "Ausencia justificada")
                            st.rerun()
                        if ac4.button("🔴 No presentado", key=f"al_nop_{aid}", use_container_width=True):
                            actualizar_estado_alerta_ausencia(aid, "NO_PRESENTADO", usuario_actual["nombre_completo"], nota_al or "Inasistencia sin justificación")
                            st.rerun()

            st.subheader("2. Reporte de Empleados que No Se Presentaron y Registro de Tardanzas")
            rf1, rf2, rf3 = st.columns([1.0, 1.0, 1.2])
            rep_d1 = rf1.date_input("Desde", value=max(per_ini, hoy_att - timedelta(days=14)), key="att_rep_d1")
            rep_d2 = rf2.date_input("Hasta", value=min(per_fin, hoy_att), min_value=rep_d1, key="att_rep_d2")
            rep_clas = rf3.selectbox("Filtrar ausencias", ["Todas", "🔴 Ausencia No Justificada", "✅ Ausencia Justificada"], key="att_rep_clas")

            aus_rep_df, tard_rep_df = construir_reporte_ausencias_y_tardanzas(
                turnos_df=turnos_df,
                fichajes_df_in=fichajes_df,
                permisos_df_in=permisos_asist_df,
                fecha_desde=rep_d1,
                fecha_hasta=rep_d2,
            )

            n_aus_nj = int((aus_rep_df["Clasificación"] == "🔴 Ausencia No Justificada").sum()) if not aus_rep_df.empty else 0
            n_aus_j = int((aus_rep_df["Clasificación"] == "✅ Ausencia Justificada").sum()) if not aus_rep_df.empty else 0
            km1, km2, km3 = st.columns(3)
            km1.metric("🔴 Ausencias No Justificadas", n_aus_nj)
            km2.metric("✅ Ausencias Justificadas (Permiso)", n_aus_j)
            km3.metric("⏰ Tardanzas Registradas", len(tard_rep_df))

            if rep_clas != "Todas" and not aus_rep_df.empty:
                aus_rep_show = aus_rep_df[aus_rep_df["Clasificación"] == rep_clas].copy()
            else:
                aus_rep_show = aus_rep_df.copy()

            st.markdown("**📋 Reporte de Empleados que No Se Presentaron**")
            if aus_rep_show.empty:
                st.info("No se registran inasistencias en el rango seleccionado.")
            else:
                st.dataframe(
                    aus_rep_show[["Fecha", "Código", "Vigilante", "Localidad", "Puesto", "Horario", "Clasificación", "Motivo / Permiso", "Teléfono"]],
                    use_container_width=True,
                    hide_index=True,
                )
                cols_aus_exp = ["Fecha", "Código", "Vigilante", "Localidad", "Puesto", "Horario", "Clasificación", "Motivo / Permiso", "Teléfono"]
                df_aus_exp = aus_rep_show[cols_aus_exp].copy()
                pdf_aus_bytes = generar_reporte_pdf_bytes(
                    titulo="Reporte de Empleados No Presentados (Ausencias)",
                    subtitulo=f"Rango: {rep_d1} al {rep_d2}",
                    kpis=[
                        ("Ausencias No Justificadas", str(n_aus_nj)),
                        ("Ausencias Justificadas", str(n_aus_j)),
                        ("Tardanzas", str(len(tard_rep_df))),
                    ],
                    secciones=[{
                        "titulo": "Detalle de Inasistencias",
                        "headers": cols_aus_exp,
                        "rows": df_aus_exp.values.tolist(),
                    }],
                    orientacion="LANDSCAPE",
                )
                xlsx_aus_bytes = generar_reporte_excel_bytes(
                    titulo="Reporte de Empleados No Presentados",
                    subtitulo=f"Rango: {rep_d1} al {rep_d2}",
                    hojas=[{"nombre": "Ausencias", "titulo": "Empleados No Presentados", "df": df_aus_exp}],
                )
                c_ex1, c_ex2, c_ex3 = st.columns(3)
                c_ex1.download_button(
                    "📄 Exportar Ausencias (PDF)",
                    data=pdf_aus_bytes,
                    file_name=f"reporte_ausencias_{rep_d1}_{rep_d2}.pdf",
                    mime="application/pdf",
                    key="att_dl_aus_pdf",
                    type="primary",
                    use_container_width=True,
                )
                c_ex2.download_button(
                    "📊 Exportar Ausencias (Excel)",
                    data=xlsx_aus_bytes,
                    file_name=f"reporte_ausencias_{rep_d1}_{rep_d2}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="att_dl_aus_xlsx",
                    use_container_width=True,
                )
                if permisos.get("control_disciplinario", False):
                    if c_ex3.button("⚖️ Ir a Control Disciplinario", key="att_go_disc_btn", use_container_width=True):
                        st.session_state["modulo_key"] = "control_disciplinario"
                        st.rerun()

            st.markdown("**⏰ Registro de Tardanzas**")
            if tard_rep_df.empty:
                st.success("No se detectaron tardanzas por encima de la tolerancia en este rango.")
            else:
                st.dataframe(
                    tard_rep_df[["Fecha", "Código", "Vigilante", "Localidad", "Puesto", "Hora Programada", "Hora Ponche", "Retraso (min)", "Tolerancia (min)", "Método"]],
                    use_container_width=True,
                    hide_index=True,
                )

    # --------------------------------------------------------------------------
    # TAB 4: CORRECCIONES DE PONCHE (CON AUTORIZACIÓN DEL ADMINISTRADOR)
    # --------------------------------------------------------------------------
    elif att_subvista == "correcciones":
        st.subheader("Solicitudes de Corrección de Ponche")
        if es_empleado:
            sc_vista = solicitudes_cor_df[solicitudes_cor_df["empleado_id"] == emp_att_id].copy() if not solicitudes_cor_df.empty else pd.DataFrame()
        else:
            sc_vista = solicitudes_cor_df.copy()

        if sc_vista.empty:
            st.info("No hay solicitudes de corrección de ponche registradas. Puedes crear una con el botón superior '📝 Solicitar corrección de ponche'.")
        else:
            pend_vis = sc_vista[sc_vista["estado"] == "PENDIENTE"]
            if es_admin_asist and not pend_vis.empty:
                st.markdown(f"**⏳ Pendientes de Autorización ({len(pend_vis)})**")
                for _, sr in pend_vis.iterrows():
                    sid = int(sr["id"])
                    orig_txt = (
                        f"{formatear_fecha_hora_legible(sr['entrada_original'])} → {formatear_fecha_hora_legible(sr['salida_original'])}"
                        if pd.notna(sr.get("fichaje_id"))
                        else "Ponche nuevo (no registrado)"
                    )
                    prop_txt = f"{formatear_fecha_hora_legible(sr['entrada_propuesta'])} → {formatear_fecha_hora_legible(sr['salida_propuesta'])}"
                    with st.container(border=True):
                        st.markdown(
                            f"**#{sid} · {sr['codigo_empleado']} — {sr['nombre_empleado']}** · `{sr['tipo_solicitud']}`\n\n"
                            f"- 📍 **Puesto:** [{sr['localidad']}] {sr['puesto_nombre']}\n"
                            f"- ⏪ **Antes:** `{orig_txt}`\n"
                            f"- ⏩ **Propuesto:** `{prop_txt}` (Descanso: {int(sr.get('descanso_min_propuesto') or 0)} min)\n"
                            f"- 💬 **Motivo:** {sr['motivo']} *(Solicitado por {sr['solicitado_por_nombre']})*"
                        )
                        ac1, ac2, ac3 = st.columns([2.1, 0.95, 0.95], vertical_alignment="bottom")
                        nota_rev_c = ac1.text_input("Nota de autorización", placeholder="Ej. Verificado con relevo de garita", key=f"cor_nota_{sid}")
                        if ac2.button("✅ Autorizar", key=f"cor_apr_{sid}", type="primary", use_container_width=True):
                            ok_c, msg_c = resolver_solicitud_correccion_ponche(
                                solicitud_id=sid,
                                aprobar=True,
                                nota_revision=nota_rev_c,
                                usuario_admin=usuario_actual,
                                jornada_estandar_h=jornada_std,
                                factor_hora_extra=factor_extra,
                                plus_nocturnidad=plus_noche,
                            )
                            if ok_c:
                                st.success(msg_c)
                                st.rerun()
                            else:
                                st.error(msg_c)
                        if ac3.button("❌ Rechazar", key=f"cor_rej_{sid}", use_container_width=True):
                            ok_c, msg_c = resolver_solicitud_correccion_ponche(
                                solicitud_id=sid,
                                aprobar=False,
                                nota_revision=nota_rev_c,
                                usuario_admin=usuario_actual,
                                jornada_estandar_h=jornada_std,
                                factor_hora_extra=factor_extra,
                                plus_nocturnidad=plus_noche,
                            )
                            if ok_c:
                                st.warning(msg_c)
                                st.rerun()

            st.markdown("**📋 Historial de Correcciones**")
            t_sc = sc_vista.copy()
            t_sc["Entrada Prop."] = t_sc["entrada_propuesta"].apply(formatear_fecha_hora_legible)
            t_sc["Salida Prop."] = t_sc["salida_propuesta"].apply(formatear_fecha_hora_legible)
            t_sc["Estado"] = t_sc["estado"].map({"PENDIENTE": "⏳ Pendiente", "APROBADA": "✅ Autorizada", "RECHAZADA": "❌ Rechazada"}).fillna(t_sc["estado"])
            st.dataframe(
                t_sc[["id", "codigo_empleado", "nombre_empleado", "tipo_solicitud", "puesto_nombre", "Entrada Prop.", "Salida Prop.", "motivo", "Estado", "revisado_por_nombre", "nota_revision"]].rename(
                    columns={
                        "id": "ID", "codigo_empleado": "Código", "nombre_empleado": "Vigilante",
                        "tipo_solicitud": "Tipo", "puesto_nombre": "Puesto", "motivo": "Motivo",
                        "revisado_por_nombre": "Revisado por", "nota_revision": "Nota Admin",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )


elif modulo_key == "finanzas_contabilidad":
    import calendar as _cal_ctb
    import html as _html_ctb

    puede_editar_ctb = usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO", "CONTABLE")
    etq_mon_titulo = f"{moneda_cod} · {moneda_sec_cod}" if moneda_sec_activa else moneda_cod
    st.title(f"💼 Contabilidad y Finanzas ({etq_mon_titulo})")

    cerrados = fichajes_df[fichajes_df["estado"] == "CERRADO"].copy()
    bruto_nomina = float(cerrados["coste_laboral"].sum()) if not cerrados.empty else 0.0
    ingresos_brutos = float(cerrados["ingreso_facturado"].sum()) if not cerrados.empty else 0.0

    # Carga centralizada (sin duplicaciones: reutiliza facturas_emitidas, pagos_clientes, nóminas y herramientas)
    sincronizar_estados_facturas_vencidas()
    sincronizar_estados_cxp_vencidas()

    ctas_raw_df = cargar_cuentas_bancarias(solo_activas=True)
    gastos_df = cargar_gastos_operativos()
    cxp_df = cargar_cuentas_por_pagar()
    movs_bco_df = cargar_movimientos_bancarios()
    activos_df = cargar_activos_fijos()
    pag_cli_ctb_df = cargar_pagos_clientes()
    nom_corr_df = cargar_nominas_corridas()
    conn_fc = get_connection()
    fac_ctb_df = pd.read_sql_query(
        "SELECT fa.*, ec.nombre AS empresa_cliente FROM facturas_emitidas fa JOIN empresas_cliente ec ON fa.empresa_cliente_id = ec.id ORDER BY fa.fecha_emision DESC",
        conn_fc,
    )
    cl_pend_eur = float(conn_fc.execute("SELECT COALESCE(SUM(monto_eur), 0.0) FROM cumplimiento_legal_pagos WHERE estado != 'PAGADO'").fetchone()[0] or 0.0)
    cl_pend_cnt = int(conn_fc.execute("SELECT COUNT(*) FROM cumplimiento_legal_pagos WHERE estado != 'PAGADO'").fetchone()[0] or 0)
    conn_fc.close()

    ctas_res_df, mov_uni_df = calcular_saldos_cuentas_y_unificado(
        ctas_raw_df, pag_cli_ctb_df, gastos_df, movs_bco_df,
        moneda_cod, moneda_tasa, tasa_sec_a_prin, moneda_sec_cod, moneda_sec_activa,
    )

    # Top bar: selector de moneda (si hay 2.ª moneda) + interruptor Modo Privacidad estilo QuickBooks
    top_f1, top_f2 = st.columns([2.8, 1.0], vertical_alignment="center")
    if moneda_sec_activa:
        modo_vista_fin = top_f1.radio(
            "💱 Visualizar importes contables en:",
            ["PRINCIPAL", "SECUNDARIA", "AMBAS"],
            horizontal=True,
            format_func=lambda m: {
                "PRINCIPAL": f"{MONEDAS_DISPONIBLES[moneda_cod]['nombre']} (Principal)",
                "SECUNDARIA": f"{MONEDAS_DISPONIBLES[moneda_sec_cod]['nombre']} (Secundaria)",
                "AMBAS": f"Ambas ({moneda_cod} + {moneda_sec_cod})",
            }[m],
            key="fin_modo_moneda_vista",
        )
    else:
        modo_vista_fin = "PRINCIPAL"
        top_f1.caption("Registra gastos, cuentas por pagar, bancos, conciliación, activos y mide cuánto deja cada puesto y cliente.")

    privacidad_qb = top_f2.toggle("🔒 Privacidad", value=False, key="qb_privacy_toggle", help="Oculta los importes en el Resumen General (como en QuickBooks).")

    def _fmt_f(val_base: float) -> str:
        return fmt_mon_modo(val_base, modo_vista_fin)

    def _fmt_qb(val_base: float) -> str:
        return "•••••" if privacidad_qb else _fmt_f(val_base)

    # Sub-navegación limpia horizontal
    n_cxp_venc = int((cxp_df["estado"] == "VENCIDA").sum()) if not cxp_df.empty else 0
    fin_vistas = ["resumen", "nomina", "gastos_cxp", "bancos", "activos", "reportes", "impuestos_prest"]
    fin_etq = {
        "resumen": "📊 Resumen",
        "nomina": "💵 Nómina",
        "gastos_cxp": f"💸 Gastos y CxP ({n_cxp_venc})" if n_cxp_venc > 0 else "💸 Gastos y CxP",
        "bancos": "🏦 Caja y Bancos",
        "activos": "🏗️ Activos Fijos",
        "reportes": "📑 Reportes y Costos",
        "impuestos_prest": "🧾 Impuestos",
    }
    if st.session_state.get("fin_subvista") not in fin_vistas:
        st.session_state["fin_subvista"] = "resumen"

    fnav_cols = st.columns(len(fin_vistas), gap="small")
    for idx_fv, fv_k in enumerate(fin_vistas):
        if fnav_cols[idx_fv].button(
            fin_etq[fv_k],
            key=f"fin_nav_{fv_k}",
            type="primary" if st.session_state["fin_subvista"] == fv_k else "secondary",
            use_container_width=True,
        ):
            st.session_state["fin_subvista"] = fv_k
            st.rerun()

    fin_subvista = st.session_state["fin_subvista"]
    hoy_ctb = date.today()
    mes_act_k = hoy_ctb.strftime("%Y-%m")
    mes_prev_d = (hoy_ctb.replace(day=1) - timedelta(days=1))
    mes_prev_k = mes_prev_d.strftime("%Y-%m")
    pct_pat_cfg = float(cfg_portal["pct_aporte_patronal"])

    def _rango_filtro_qb(etq_per: str):
        if etq_per == "Este mes":
            return hoy_ctb.replace(day=1), hoy_ctb, f"{MESES_LARGO_ES[hoy_ctb.month]} {hoy_ctb.year}"
        if etq_per == "Mes anterior":
            return mes_prev_d.replace(day=1), mes_prev_d, f"{MESES_LARGO_ES[mes_prev_d.month]} {mes_prev_d.year}"
        if etq_per == "Últimos 30 días":
            return hoy_ctb - timedelta(days=29), hoy_ctb, "Últimos 30 días"
        if etq_per == "Últimos 90 días":
            return hoy_ctb - timedelta(days=89), hoy_ctb, "Últimos 90 días"
        return date(2000, 1, 1), date(2099, 12, 31), "Todo el historial"

    # ==========================================================================
    # SUBVISTA 1: RESUMEN GENERAL (RÉPLICA 2×3 DE QUICKBOOKS BUSINESS OVERVIEW)
    # ==========================================================================
    if fin_subvista == "resumen":
        # Calcular saldo total en Caja y Bancos (sin restar deuda de tarjeta o incluyéndola neta)
        saldo_caja_bancos = float(ctas_res_df["saldo_libros_eur"].sum()) if not ctas_res_df.empty else 0.0

        # ------------------------------------------------------------------
        # FILA 1 (3 TARJETAS IGUALES): FLUJO DE EFECTIVO | GASTOS | P&L
        # ------------------------------------------------------------------
        r1_c1, r1_c2, r1_c3 = st.columns(3, gap="medium")

        # TARJETA 1: CASH FLOW (FLUJO DE EFECTIVO)
        with r1_c1:
            with st.container(border=True):
                st.markdown(
                    '<div class="qb-card-hdr"><span class="qb-card-title">FLUJO DE EFECTIVO</span>'
                    '<span style="font-size:0.75rem; color:#64748b;">Últimos 4 meses</span></div>'
                    f'<div class="qb-big-val">{_fmt_qb(saldo_caja_bancos)}</div>'
                    '<div class="qb-sub">Saldo actual en caja y bancos</div>',
                    unsafe_allow_html=True,
                )
                cf_4m_df = calcular_flujo_efectivo_mensual(mov_uni_df, nom_corr_df, fichajes_df, pct_pat_cfg, meses_atras=4)
                fig_cf = go.Figure()
                fig_cf.add_trace(go.Bar(
                    name="Entradas",
                    x=cf_4m_df["mes_lbl"],
                    y=[conv(v) for v in cf_4m_df["entradas_eur"]],
                    marker_color="#4ade80",
                ))
                fig_cf.add_trace(go.Bar(
                    name="Salidas",
                    x=cf_4m_df["mes_lbl"],
                    y=[conv(v) for v in cf_4m_df["salidas_eur"]],
                    marker_color="#15803d",
                ))
                fig_cf.update_layout(
                    barmode="group",
                    height=205,
                    margin=dict(l=8, r=8, t=8, b=34),
                    plot_bgcolor="#ffffff",
                    paper_bgcolor="#ffffff",
                    legend=dict(orientation="h", yanchor="top", y=-0.16, xanchor="center", x=0.5, font=dict(size=11)),
                    xaxis=dict(showgrid=False, tickfont=dict(size=11, color="#334155")),
                    yaxis=dict(showgrid=True, gridcolor="#f1f5f9", tickfont=dict(size=10, color="#64748b"), showticklabels=(not privacidad_qb)),
                    bargap=0.28,
                    bargroupgap=0.1,
                )
                st.plotly_chart(fig_cf, use_container_width=True, config={"displayModeBar": False})

        # TARJETA 2: EXPENSES (GASTOS)
        with r1_c2:
            with st.container(border=True):
                eh1, eh2 = st.columns([1.2, 1.15], vertical_alignment="center")
                eh1.markdown('<span class="qb-card-title">GASTOS</span>', unsafe_allow_html=True)
                per_exp_sel = eh2.selectbox("Período gastos", ["Este mes", "Mes anterior", "Últimos 90 días", "Todo el historial"], key="qb_exp_per", label_visibility="collapsed")
                d_e1, d_e2, lbl_e_p = _rango_filtro_qb(per_exp_sel)
                g_sub = pd.DataFrame()
                if not gastos_df.empty:
                    gd = pd.to_datetime(gastos_df["fecha"], errors="coerce").dt.date
                    g_sub = gastos_df[(gd >= d_e1) & (gd <= d_e2)].copy()
                tot_exp_qb = float(g_sub["monto_eur"].sum()) if not g_sub.empty else 0.0

                st.markdown(
                    f'<div class="qb-big-val">{_fmt_qb(tot_exp_qb)}</div>'
                    f'<div class="qb-sub">{_html_ctb.escape(lbl_e_p)}</div>',
                    unsafe_allow_html=True,
                )
                dc_q1, dc_q2 = st.columns([1.0, 1.15], vertical_alignment="center")
                pal_exp = ["#0d9488", "#06b6d4", "#0284c7", "#3b82f6", "#6366f1", "#94a3b8"]
                if not g_sub.empty and tot_exp_qb > 0:
                    grp_e = g_sub.groupby("categoria", as_index=False)["monto_eur"].sum().sort_values("monto_eur", ascending=False).head(5)
                    fig_ed = go.Figure(data=[go.Pie(
                        labels=grp_e["categoria"],
                        values=[conv(v) for v in grp_e["monto_eur"]],
                        hole=0.68,
                        marker=dict(colors=pal_exp[:len(grp_e)], line=dict(color="#ffffff", width=2)),
                        textinfo="none",
                        hoverinfo="skip" if privacidad_qb else "label+percent",
                    )])
                    fig_ed.update_layout(showlegend=False, margin=dict(l=2, r=2, t=2, b=2), height=165, paper_bgcolor="#ffffff")
                    dc_q1.plotly_chart(fig_ed, use_container_width=True, config={"displayModeBar": False})
                    rows_eh = []
                    for i_e, (_, er_q) in enumerate(grp_e.head(4).iterrows()):
                        rows_eh.append(
                            f'<div class="qb-exp-row">'
                            f'<span class="qb-exp-dot" style="background:{pal_exp[i_e % len(pal_exp)]};"></span>'
                            f'<div style="min-width:0;">'
                            f'<div style="font-weight:800; color:#0f172a; line-height:1.1;">{_fmt_qb(float(er_q["monto_eur"]))}</div>'
                            f'<div style="font-size:0.72rem; color:#64748b; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">{_html_ctb.escape(str(er_q["categoria"])[:20])}</div>'
                            f'</div></div>'
                        )
                    dc_q2.markdown("".join(rows_eh), unsafe_allow_html=True)
                else:
                    dc_q1.caption("Sin gastos en este período.")
                    dc_q2.caption("Registra gastos en **Gastos y CxP**.")

        # TARJETA 3: PROFIT AND LOSS (ESTADO DE RESULTADOS)
        with r1_c3:
            with st.container(border=True):
                plh1, plh2 = st.columns([1.35, 1.05], vertical_alignment="center")
                plh1.markdown('<span class="qb-card-title">RESULTADOS (P&amp;L)</span>', unsafe_allow_html=True)
                per_pl_sel = plh2.selectbox("Período P&L", ["Este mes", "Mes anterior", "Últimos 90 días", "Todo el historial"], key="qb_pl_per", label_visibility="collapsed")
                d_p1, d_p2, lbl_p_p = _rango_filtro_qb(per_pl_sel)

                # Ingresos devengados/facturados en el período (si no hay facturas, usa horas cerradas)
                ing_pl_eur = 0.0
                if not fac_ctb_df.empty:
                    fd_p = pd.to_datetime(fac_ctb_df["fecha_emision"], errors="coerce").dt.date
                    f_sub_pl = fac_ctb_df[(fac_ctb_df["estado"] != "BORRADOR") & (fd_p >= d_p1) & (fd_p <= d_p2)]
                    ing_pl_eur = sum(_monto_a_eur_base(r["subtotal"], r["moneda_codigo"], r.get("tasa_aplicada", 1.0), moneda_cod, moneda_tasa, tasa_sec_a_prin, moneda_sec_cod, moneda_sec_activa) for _, r in f_sub_pl.iterrows())
                if ing_pl_eur <= 0 and not cerrados.empty:
                    cd_p = pd.to_datetime(cerrados["entrada"], errors="coerce").dt.date
                    c_sub_pl = cerrados[(cd_p >= d_p1) & (cd_p <= d_p2)]
                    ing_pl_eur = float(c_sub_pl["ingreso_facturado"].sum()) if not c_sub_pl.empty else 0.0

                # Nómina + aportes en el período
                nom_pl_eur = 0.0
                if not cerrados.empty:
                    cd_p = pd.to_datetime(cerrados["entrada"], errors="coerce").dt.date
                    c_sub_n = cerrados[(cd_p >= d_p1) & (cd_p <= d_p2)]
                    nom_pl_eur = float(c_sub_n["coste_laboral"].sum()) * (1.0 + pct_pat_cfg / 100.0) if not c_sub_n.empty else 0.0

                # Gastos operativos en el período + depreciación mensual estimada
                gast_pl_eur = 0.0
                n_gast_rev = 0
                if not gastos_df.empty:
                    gd_p = pd.to_datetime(gastos_df["fecha"], errors="coerce").dt.date
                    g_sub_pl = gastos_df[(gd_p >= d_p1) & (gd_p <= d_p2)]
                    gast_pl_eur = float(g_sub_pl["monto_eur"].sum()) if not g_sub_pl.empty else 0.0
                    n_gast_rev = int((g_sub_pl["revisado"] == 0).sum()) if not g_sub_pl.empty else 0
                n_ing_rev = int((pag_cli_ctb_df["revisado"] == 0).sum()) if (not pag_cli_ctb_df.empty and "revisado" in pag_cli_ctb_df.columns) else 0
                dep_mes_tot = float(activos_df["dep_mensual_eur"].sum()) if not activos_df.empty else 0.0
                meses_mult = 1.0 if per_pl_sel in ("Este mes", "Mes anterior", "Últimos 30 días") else (3.0 if per_pl_sel == "Últimos 90 días" else 4.0)
                egresos_pl_eur = round(nom_pl_eur + gast_pl_eur + dep_mes_tot * meses_mult, 2)
                net_pl_eur = round(ing_pl_eur - egresos_pl_eur, 2)

                max_pl = max(1.0, ing_pl_eur, egresos_pl_eur)
                w_in_tot = int(round((ing_pl_eur / max_pl) * 100))
                w_in_h = min(w_in_tot, 18 if n_ing_rev > 0 else 0)
                w_in_s = max(0, w_in_tot - w_in_h)
                w_out_tot = int(round((egresos_pl_eur / max_pl) * 100))
                w_out_h = min(w_out_tot, 18 if n_gast_rev > 0 else 0)
                w_out_s = max(0, w_out_tot - w_out_h)
                cls_net = "qb-big-val qb-big-val-neg" if net_pl_eur < 0 else "qb-big-val"

                st.markdown(
                    f'<div class="{cls_net}">{_fmt_qb(net_pl_eur)}</div>'
                    f'<div class="qb-sub">Utilidad neta · {_html_ctb.escape(lbl_p_p)}</div>'
                    '<div class="qb-pl-row">'
                    f'<div class="qb-pl-top"><div><div class="qb-pl-num">{_fmt_qb(ing_pl_eur)}</div><div class="qb-pl-lbl">Ingresos</div></div>'
                    f'<span class="qb-pl-rev">{n_ing_rev} por revisar</span></div>'
                    f'<div class="qb-pl-track"><div class="qb-pl-fill-in" style="width:{w_in_s}%;"></div><div class="qb-pl-hatch-in" style="width:{w_in_h}%;"></div></div>'
                    '</div>'
                    '<div class="qb-pl-row" style="margin-bottom:0.2rem;">'
                    f'<div class="qb-pl-top"><div><div class="qb-pl-num">{_fmt_qb(egresos_pl_eur)}</div><div class="qb-pl-lbl">Nómina + Gastos + Deprec.</div></div>'
                    f'<span class="qb-pl-rev">{n_gast_rev} por revisar</span></div>'
                    f'<div class="qb-pl-track"><div class="qb-pl-fill-out" style="width:{w_out_s}%;"></div><div class="qb-pl-hatch-out" style="width:{w_out_h}%;"></div></div>'
                    '</div>',
                    unsafe_allow_html=True,
                )

        # ------------------------------------------------------------------
        # FILA 2 (3 TARJETAS IGUALES): FACTURAS (CxC) | VENTAS | CAJA Y BANCOS
        # ------------------------------------------------------------------
        r2_c1, r2_c2, r2_c3 = st.columns(3, gap="medium")

        # TARJETA 4: INVOICES (FACTURAS / CUENTAS POR COBRAR)
        with r2_c1:
            with st.container(border=True):
                st.markdown('<div class="qb-card-hdr"><span class="qb-card-title">FACTURAS (CxC)</span><span style="font-size:0.73rem; color:#64748b;">Sincronizado</span></div>', unsafe_allow_html=True)
                venc_eur, novenc_eur = 0.0, 0.0
                if not fac_ctb_df.empty:
                    f_ab = fac_ctb_df[(fac_ctb_df["estado"] != "BORRADOR") & (fac_ctb_df["saldo_pendiente"].fillna(0) > 0.01)]
                    for _, fr_i in f_ab.iterrows():
                        s_e = _monto_a_eur_base(fr_i["saldo_pendiente"], fr_i["moneda_codigo"], fr_i.get("tasa_aplicada", 1.0), moneda_cod, moneda_tasa, tasa_sec_a_prin, moneda_sec_cod, moneda_sec_activa)
                        if str(fr_i["estado"]).upper() == "VENCIDA":
                            venc_eur += s_e
                        else:
                            novenc_eur += s_e
                tot_unpaid_eur = venc_eur + novenc_eur
                w_venc = int(round((venc_eur / tot_unpaid_eur) * 100)) if tot_unpaid_eur > 0 else 0

                cob_conc_eur, cob_noconc_eur = 0.0, 0.0
                hace_30 = hoy_ctb - timedelta(days=30)
                if not pag_cli_ctb_df.empty:
                    pd_30 = pd.to_datetime(pag_cli_ctb_df["fecha_pago"], errors="coerce").dt.date
                    p30 = pag_cli_ctb_df[pd_30 >= hace_30]
                    for _, pr_i in p30.iterrows():
                        m_e = _monto_a_eur_base(pr_i["monto_recibido"], pr_i["moneda_codigo"], pr_i.get("tasa_aplicada", 1.0), moneda_cod, moneda_tasa, tasa_sec_a_prin, moneda_sec_cod, moneda_sec_activa)
                        if int(pr_i.get("conciliado") or 0) == 1:
                            cob_conc_eur += m_e
                        else:
                            cob_noconc_eur += m_e
                tot_paid30 = cob_conc_eur + cob_noconc_eur
                w_noconc = int(round((cob_noconc_eur / tot_paid30) * 100)) if tot_paid30 > 0 else 0
                w_conc = (100 - w_noconc) if tot_paid30 > 0 else 0

                st.markdown(
                    f'<div class="qb-inv-head"><b>{_fmt_qb(tot_unpaid_eur)}</b> Por cobrar · últimos 365 días</div>'
                    f'<div class="qb-inv-split">'
                    f'<div><div class="qb-inv-num">{_fmt_qb(venc_eur)}</div><div class="qb-inv-lbl">Vencidas</div></div>'
                    f'<div style="text-align:right;"><div class="qb-inv-num">{_fmt_qb(novenc_eur)}</div><div class="qb-inv-lbl">Por vencer</div></div>'
                    f'</div>'
                    f'<div class="qb-inv-bar"><div style="width:{w_venc}%; background:#f97316; height:100%;"></div>'
                    f'<div style="width:{100 - w_venc if tot_unpaid_eur > 0 else 0}%; background:#e2e8f0; height:100%;"></div></div>'
                    f'<div class="qb-inv-head"><b>{_fmt_qb(tot_paid30)}</b> Cobrado · últimos 30 días</div>'
                    f'<div class="qb-inv-split">'
                    f'<div><div class="qb-inv-num">{_fmt_qb(cob_noconc_eur)}</div><div class="qb-inv-lbl">Por conciliar</div></div>'
                    f'<div style="text-align:right;"><div class="qb-inv-num">{_fmt_qb(cob_conc_eur)}</div><div class="qb-inv-lbl">Conciliado</div></div>'
                    f'</div>'
                    f'<div class="qb-inv-bar" style="margin-bottom:0.4rem;"><div style="width:{w_noconc}%; background:#84cc16; height:100%;"></div>'
                    f'<div style="width:{w_conc}%; background:#16a34a; height:100%;"></div></div>',
                    unsafe_allow_html=True,
                )
                if permisos.get("clientes_facturacion", False):
                    if st.button("🧾 Abrir Clientes y Facturación", key="qb_go_cxc", use_container_width=True):
                        st.session_state["modulo_key"] = "clientes_facturacion"
                        st.rerun()

        # TARJETA 5: SALES (INGRESOS / VENTAS COBRADAS)
        with r2_c2:
            with st.container(border=True):
                sh1, sh2 = st.columns([1.2, 1.15], vertical_alignment="center")
                sh1.markdown('<span class="qb-card-title">INGRESOS / VENTAS</span>', unsafe_allow_html=True)
                per_sal_sel = sh2.selectbox("Período ventas", ["Todo el historial", "Este mes", "Últimos 30 días", "Mes anterior"], key="qb_sal_per", label_visibility="collapsed")
                d_s1, d_s2, lbl_s_p = _rango_filtro_qb(per_sal_sel)

                pts_s = []
                if not pag_cli_ctb_df.empty:
                    pd_s = pd.to_datetime(pag_cli_ctb_df["fecha_pago"], errors="coerce").dt.date
                    p_sub_s = pag_cli_ctb_df[(pd_s >= d_s1) & (pd_s <= d_s2)].copy()
                    for _, rs_p in p_sub_s.iterrows():
                        pts_s.append({
                            "fecha": str(rs_p["fecha_pago"])[:10],
                            "monto_eur": _monto_a_eur_base(rs_p["monto_recibido"], rs_p["moneda_codigo"], rs_p.get("tasa_aplicada", 1.0), moneda_cod, moneda_tasa, tasa_sec_a_prin, moneda_sec_cod, moneda_sec_activa),
                        })
                if not pts_s and not fac_ctb_df.empty:
                    fd_s = pd.to_datetime(fac_ctb_df["fecha_emision"], errors="coerce").dt.date
                    f_sub_s = fac_ctb_df[(fac_ctb_df["estado"] != "BORRADOR") & (fd_s >= d_s1) & (fd_s <= d_s2)]
                    for _, rs_f in f_sub_s.iterrows():
                        pts_s.append({
                            "fecha": str(rs_f["fecha_emision"])[:10],
                            "monto_eur": _monto_a_eur_base(rs_f["total_factura"], rs_f["moneda_codigo"], rs_f.get("tasa_aplicada", 1.0), moneda_cod, moneda_tasa, tasa_sec_a_prin, moneda_sec_cod, moneda_sec_activa),
                        })
                tot_sal_qb = sum(x["monto_eur"] for x in pts_s)
                st.markdown(
                    f'<div class="qb-big-val">{_fmt_qb(tot_sal_qb)}</div>'
                    f'<div class="qb-sub">Cobros registrados · {_html_ctb.escape(lbl_s_p)}</div>',
                    unsafe_allow_html=True,
                )
                if pts_s:
                    df_sal = pd.DataFrame(pts_s).groupby("fecha", as_index=False)["monto_eur"].sum().sort_values("fecha")
                    df_sal["val"] = [conv(v) for v in df_sal["monto_eur"]]
                    fig_sal = go.Figure(data=[go.Scatter(
                        x=df_sal["fecha"],
                        y=df_sal["val"],
                        mode="lines+markers",
                        line=dict(color="#22c55e", width=2.5),
                        marker=dict(size=8, color="#ffffff", line=dict(color="#16a34a", width=2.2)),
                        hoverinfo="skip" if privacidad_qb else "x+y",
                    )])
                    fig_sal.update_layout(
                        height=188,
                        margin=dict(l=8, r=8, t=10, b=28),
                        plot_bgcolor="#ffffff",
                        paper_bgcolor="#ffffff",
                        xaxis=dict(showgrid=False, tickfont=dict(size=10, color="#64748b")),
                        yaxis=dict(showgrid=True, gridcolor="#f1f5f9", tickfont=dict(size=10, color="#64748b"), showticklabels=(not privacidad_qb)),
                    )
                    st.plotly_chart(fig_sal, use_container_width=True, config={"displayModeBar": False})
                else:
                    st.info("Sin cobros en este período.")

        # TARJETA 6: BANK ACCOUNTS (CAJA Y BANCOS)
        with r2_c3:
            with st.container(border=True):
                st.markdown('<div class="qb-card-hdr"><span class="qb-card-title">CAJA Y BANCOS</span><span style="font-size:0.85rem;">🏦</span></div>', unsafe_allow_html=True)
                if ctas_res_df.empty:
                    st.info("No hay cuentas registradas.")
                else:
                    b_html = []
                    for _, bkr in ctas_res_df.head(3).iterrows():
                        dif_b = float(bkr["diferencia_eur"])
                        est_dif = (
                            '<span class="qb-bank-ok">✓ Conciliada</span>'
                            if abs(dif_b) < 0.05
                            else f'<span class="qb-bank-diff">Dif: {_fmt_qb(dif_b)}</span>'
                        )
                        b_html.append(
                            '<div class="qb-bank-row">'
                            f'<div class="qb-bank-top"><span class="qb-bank-name">{_html_ctb.escape(str(bkr["nombre"]))}</span>'
                            f'<span class="qb-bank-badge">{int(bkr["por_conciliar"])} por revisar</span></div>'
                            f'<div class="qb-bank-grid"><span>Saldo en banco</span><b>{_fmt_qb(float(bkr["saldo_banco_externo_eur"]))}</b></div>'
                            f'<div class="qb-bank-grid"><span>En sistema (libros)</span><b>{_fmt_qb(float(bkr["saldo_libros_eur"]))}</b></div>'
                            f'<div class="qb-bank-grid"><span>{_html_ctb.escape(str(bkr["entidad"] or bkr["tipo"]))}</span>{est_dif}</div>'
                            '</div>'
                        )
                    st.markdown("".join(b_html), unsafe_allow_html=True)
                st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
                bf1, bf2 = st.columns(2, gap="small")
                if bf1.button("🔗 Conciliar cuentas", key="qb_go_conc", use_container_width=True):
                    st.session_state["fin_subvista"] = "bancos"
                    st.rerun()
                if bf2.button("📋 Ver movimientos", key="qb_go_movs", use_container_width=True):
                    st.session_state["fin_subvista"] = "bancos"
                    st.rerun()

        # ------------------------------------------------------------------
        # FRANJA INFERIOR: SALUD POR PUESTO DE SEGURIDAD + ALERTAS CxP
        # ------------------------------------------------------------------
        df_p_qb, df_c_qb = calcular_costos_puestos_y_clientes(
            puestos_df, empresas_df, fichajes_df, gastos_df, fac_ctb_df,
            pct_pat_cfg, moneda_cod, moneda_tasa, tasa_sec_a_prin, moneda_sec_cod, moneda_sec_activa,
            prorratear_gastos_fijos=True,
        )
        n_p_loss = int(df_p_qb["En_Perdida"].sum()) if not df_p_qb.empty else 0
        avg_cost_p = float(df_p_qb["Costo_Total_eur"].mean()) if not df_p_qb.empty else 0.0
        tot_cxp_pend = float(cxp_df[cxp_df["estado"] != "PAGADA"]["saldo_pendiente_eur"].sum()) if not cxp_df.empty else 0.0

        hs1, hs2 = st.columns([3.2, 1.1], vertical_alignment="center")
        hs1.markdown(
            '<div class="qb-health-strip">'
            f'🛰️ <b>Control por Puesto:</b> Costo medio <b>{_fmt_qb(avg_cost_p)}</b> / puesto · '
            f'Puestos rentables: <b>{max(0, len(df_p_qb) - n_p_loss)}</b> · '
            f'En pérdida / sin ingreso: <b>{n_p_loss}</b> &nbsp;|&nbsp; '
            f'📌 <b>Cuentas por Pagar:</b> {_fmt_qb(tot_cxp_pend)} ({n_cxp_venc} vencida/s) · '
            f'Oblig. Fiscales/TSS pend.: <b>{_fmt_qb(cl_pend_eur)}</b> ({cl_pend_cnt})'
            '</div>',
            unsafe_allow_html=True,
        )
        if hs2.button("🛰️ Ver Costo por Puesto", key="qb_go_cost_post", type="primary", use_container_width=True):
            st.session_state["fin_subvista"] = "reportes"
            st.rerun()

    # ==========================================================================
    # SUBVISTA 2: NÓMINA (MÓDULO COMPLETO EXISTENTE INTACTO)
    # ==========================================================================
    elif fin_subvista == "nomina":
        import calendar as _cal_nom
        import html as _html_nom
        import io as _io_nom
        import zipfile as _zip_nom

        puede_gestionar_nom = usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO", "CONTABLE")
        corridas_df = cargar_nominas_corridas()
        anticipos_df = cargar_anticipos_prestamos()
        novedades_df = cargar_nomina_novedades()

        perf_leg_act = cfg_portal["nomina_perfil_legal"]
        perf_meta = PERFILES_DEDUCCIONES_LEGALES.get(perf_leg_act, PERFILES_DEDUCCIONES_LEGALES["ES"])
        n_ant_pend = int((anticipos_df["estado"] == "PENDIENTE").sum()) if not anticipos_df.empty else 0
        n_nov_pend = int((novedades_df["estado"] == "PENDIENTE").sum()) if not novedades_df.empty else 0

        nom_vistas = ["dashboard", "procesar", "anticipos", "novedades", "comprobantes"]
        nom_etq = {
            "dashboard": "📊 Dashboard de Nómina",
            "procesar": "🧮 Procesar Nómina y Pre-Cierre",
            "anticipos": f"💳 Anticipos y Préstamos ({n_ant_pend})" if n_ant_pend > 0 else "💳 Anticipos y Préstamos",
            "novedades": f"🎁 Bonos y Descuentos ({n_nov_pend})" if n_nov_pend > 0 else "🎁 Bonos y Descuentos",
            "comprobantes": "🧾 Comprobantes PDF",
        }
        if st.session_state.get("nom_subvista") not in nom_vistas:
            st.session_state["nom_subvista"] = "dashboard"

        c_nnav = st.columns(len(nom_vistas), gap="small")
        for idx_nv, nv_k in enumerate(nom_vistas):
            if c_nnav[idx_nv].button(
                nom_etq[nv_k],
                key=f"nom_subnav_{nv_k}",
                type="primary" if st.session_state["nom_subvista"] == nv_k else "secondary",
                use_container_width=True,
            ):
                st.session_state["nom_subvista"] = nv_k
                st.rerun()

        if puede_gestionar_nom:
            with st.expander("⚙️ Configurar Monedas (2 Divisas), Plantillas Legales (🇩🇴 RD / 🇪🇸 España) y Parámetros de Nómina", expanded=False):
                st.markdown("**1. Plantillas Rápidas de Deducciones Legales (1 clic)**")
                pr_c1, pr_c2 = st.columns(2)
                if pr_c1.button(
                    "🇩🇴 Aplicar Plantilla República Dominicana (AFP 2.87% · SFS 3.04% · ISR Escala · Patronal 16.29%)",
                    key="btn_tpl_leg_rd",
                    use_container_width=True,
                ):
                    guardar_config_deducciones_legales("RD", 2.87, 3.04, 0.0, True, 0.0, 16.29)
                    st.success("Plantilla de República Dominicana aplicada (AFP 2.87%, SFS 3.04%, ISR Escala DGII, Aporte Patronal 16.29%).")
                    st.rerun()
                if pr_c2.button(
                    "🇪🇸 Aplicar Plantilla España (SS Empleado 6.35% · IRPF 12% · SS Empresa 30%)",
                    key="btn_tpl_leg_es",
                    use_container_width=True,
                ):
                    guardar_config_deducciones_legales("ES", 6.35, 0.0, 12.0, False, 0.0, 30.0)
                    st.success("Plantilla de España aplicada (SS Empleado 6.35%, IRPF 12%, SS Empresa 30%).")
                    st.rerun()

                st.markdown("**Porcentajes de Deducciones Legales (totalmente editables)**")
                dl1, dl2, dl3, dl4, dl5 = st.columns(5)
                in_afp = dl1.number_input("AFP / SS Emp. (%)", 0.0, 40.0, float(cfg_portal["pct_ded_afp_ss"]), 0.05, format="%.2f", key="cfg_leg_afp")
                in_sfs = dl2.number_input("SFS / Salud (%)", 0.0, 30.0, float(cfg_portal["pct_ded_sfs_salud"]), 0.05, format="%.2f", key="cfg_leg_sfs")
                in_isr = dl3.number_input("ISR / IRPF fijo (%)", 0.0, 45.0, float(cfg_portal["pct_ded_isr_irpf"]), 0.5, format="%.2f", key="cfg_leg_isr")
                in_otr = dl4.number_input("Otras legales (%)", 0.0, 20.0, float(cfg_portal["pct_ded_otras_legales"]), 0.1, format="%.2f", key="cfg_leg_otr")
                in_pat = dl5.number_input("Aporte Patronal (%)", 0.0, 50.0, float(cfg_portal["pct_aporte_patronal"]), 0.25, format="%.2f", key="cfg_leg_pat")
                esc_rd_chk = st.checkbox(
                    "Usar escala progresiva mensual DGII (RD) cuando ISR fijo sea 0%",
                    value=bool(cfg_portal["nomina_usar_escala_isr_rd"]),
                    key="cfg_leg_esc_rd",
                )
                if st.button("💾 Guardar Porcentajes de Deducciones Legales", key="btn_save_leg_pct", type="primary", use_container_width=True):
                    ok_l, msg_l = guardar_config_deducciones_legales(
                        perf_leg_act, in_afp, in_sfs, in_isr, esc_rd_chk, in_otr, in_pat
                    )
                    if ok_l:
                        st.success(msg_l)
                        st.rerun()

                st.divider()
                lista_cods = list(MONEDAS_DISPONIBLES.keys())
                st.markdown("**2. Sistema de Dos Monedas y Parámetros de Turno**")
                cm1, cm2 = st.columns([1.25, 1.0])
                idx_p_sel = lista_cods.index(moneda_cod) if moneda_cod in lista_cods else 0
                sel_m_prin = cm1.selectbox(
                    "Moneda Principal (Nómina y operación)",
                    lista_cods,
                    index=idx_p_sel,
                    format_func=lambda c: MONEDAS_DISPONIBLES[c]["nombre"],
                    key="nom_cfg_m_prin",
                )
                tasa_base_sug = moneda_tasa if sel_m_prin == moneda_cod else float(MONEDAS_DISPONIBLES[sel_m_prin]["tasa_defecto"])
                sel_tasa_base = cm2.number_input(
                    f"Escala base interna (1 EUR base = ? {sel_m_prin})",
                    min_value=0.0001, max_value=50000.0, value=float(tasa_base_sug),
                    step=0.05 if tasa_base_sug < 100 else 1.0,
                    format="%.4f" if tasa_base_sug < 10 else "%.2f",
                    key=f"nom_cfg_tasa_base_{sel_m_prin}",
                )
                sel_sec_on = st.checkbox("Habilitar segunda moneda (facturación y doble referencia)", value=moneda_sec_activa, key="nom_cfg_sec_on")
                opciones_sec = [c for c in lista_cods if c != sel_m_prin]
                sel_m_sec = moneda_sec_cod if moneda_sec_cod in opciones_sec else opciones_sec[0]
                sel_tasa_sec = tasa_sec_a_prin
                if sel_sec_on:
                    cs1, cs2 = st.columns([1.25, 1.0])
                    sel_m_sec = cs1.selectbox(
                        "Moneda Secundaria",
                        opciones_sec,
                        index=opciones_sec.index(sel_m_sec),
                        format_func=lambda c: MONEDAS_DISPONIBLES[c]["nombre"],
                        key=f"nom_cfg_m_sec_{sel_m_prin}",
                    )
                    tasa_par_def = tasa_sec_a_prin if (sel_m_prin == moneda_cod and sel_m_sec == moneda_sec_cod) else tasa_par_sugerida(sel_m_prin, sel_m_sec)
                    sel_tasa_sec = cs2.number_input(
                        f"Tasa de cambio (1 {sel_m_sec} = ? {sel_m_prin})",
                        min_value=0.0001, max_value=100000.0, value=float(tasa_par_def),
                        step=0.01 if tasa_par_def < 10 else 0.5,
                        format="%.4f" if tasa_par_def < 10 else "%.2f",
                        key=f"nom_cfg_tasa_par_{sel_m_prin}_{sel_m_sec}",
                    )

                cpn1, cpn2, cpn3 = st.columns(3)
                sel_jornada = cpn1.number_input("Jornada estándar diaria (h)", 4.0, 24.0, float(jornada_std), 0.5, key="nom_cfg_jornada")
                sel_fextra = cpn2.number_input("Multiplicador hora extra", 1.00, 3.00, float(factor_extra), 0.05, key="nom_cfg_fextra")
                sel_pnoche = cpn3.number_input("Plus nocturnidad (22:00–06:00)", 0.00, 1.50, float(plus_noche), 0.05, key="nom_cfg_pnoche")
                if st.button("💾 Guardar Monedas y Parámetros de Turno", key="btn_save_nom_mon_cfg", type="primary", use_container_width=True):
                    ok_cfg, msg_cfg = guardar_config_nomina_monedas(
                        sel_m_prin, sel_tasa_base, sel_sec_on, sel_m_sec, sel_tasa_sec, sel_jornada, sel_fextra, sel_pnoche
                    )
                    if ok_cfg:
                        st.success(msg_cfg)
                        st.rerun()
                    else:
                        st.error(msg_cfg)

        nom_subvista = st.session_state["nom_subvista"]
        hoy_nom = date.today()
        p_clave_hoy = hoy_nom.strftime("%Y-%m")
        p_nom_hoy = f"{MESES_LARGO_ES[hoy_nom.month]} {hoy_nom.year}"
        d_ini_mes_act = hoy_nom.replace(day=1)
        d_fin_mes_act = date(hoy_nom.year, hoy_nom.month, _cal_nom.monthrange(hoy_nom.year, hoy_nom.month)[1])

        if nom_subvista == "dashboard":
            # Barra superior del Dashboard con selector amplio
            dh1, dh2, dh3 = st.columns([1.45, 1.75, 0.9], vertical_alignment="center")
            dh1.markdown(
                f"<div style='font-size:1.22rem; font-weight:800; color:#0f172a;'>📊 Dashboard de Nómina</div>"
                f"<div style='font-size:0.8rem; color:#64748b;'>Perfil legal: <b>{perf_meta['nombre']}</b> · Moneda: <b>{moneda_cod}</b></div>",
                unsafe_allow_html=True,
            )

            opc_per_dash = ["LIVE_ACTUAL"] + (corridas_df["id"].tolist() if not corridas_df.empty else [])
            sel_dash_src = dh2.selectbox(
                "Período de Nómina",
                opc_per_dash,
                format_func=lambda v: f"📅 {p_nom_hoy} (En curso / Proyección)" if v == "LIVE_ACTUAL" else (
                    f"📅 {corridas_df.loc[corridas_df['id'] == v, 'periodo_nombre'].values[0]} "
                    f"({corridas_df.loc[corridas_df['id'] == v, 'codigo'].values[0]})"
                ),
                key="nom_dash_per_sel",
                label_visibility="collapsed",
            )
            pre_hoy_chk = verificar_pre_cierre_nomina(d_ini_mes_act, d_fin_mes_act)
            tot_alert_nom = pre_hoy_chk["bloqueos_asistencia"] + pre_hoy_chk["bloqueos_extraordinarios"]
            if dh3.button(
                f"🔔 {tot_alert_nom} Pendiente(s)" if tot_alert_nom > 0 else "🔔 Sin bloqueos",
                key="nom_dash_go_pre",
                use_container_width=True,
            ):
                st.session_state["nom_subvista"] = "procesar"
                st.rerun()

            if sel_dash_src == "LIVE_ACTUAL":
                df_d_src = previsualizar_calculo_nomina(d_ini_mes_act, d_fin_mes_act, "Mensual", cfg_portal)
                per_clave_dash = p_clave_hoy
                per_lbl_dash = f"{p_nom_hoy} (Proyección)"
                es_corrida_cerrada = False
                n_comp_gen = 0
                n_comp_proc = len(df_d_src[df_d_src["total_devengado"] > 0]) if not df_d_src.empty else 0
                n_comp_pend = max(0, len(df_d_src) - n_comp_proc)
                prev_corrida = corridas_df.iloc[0] if not corridas_df.empty else None
            else:
                corr_obj = corridas_df.loc[corridas_df["id"] == sel_dash_src].iloc[0]
                df_d_src = cargar_nomina_detalle(nomina_id=int(sel_dash_src))
                per_clave_dash = str(corr_obj["periodo_clave"])
                per_lbl_dash = str(corr_obj["periodo_nombre"])
                es_corrida_cerrada = True
                n_comp_gen = int((df_d_src["comprobante_generado"] == 1).sum()) if not df_d_src.empty else 0
                n_comp_proc = 0
                n_comp_pend = max(0, len(df_d_src) - n_comp_gen)
                prev_sub = corridas_df[corridas_df["id"] < int(sel_dash_src)]
                prev_corrida = prev_sub.iloc[0] if not prev_sub.empty else None

            n_emp_d = len(df_d_src)
            tot_base_d = float(df_d_src["sueldo_base"].sum()) if not df_d_src.empty else 0.0
            tot_ext_d = float(df_d_src["pago_horas_extra"].sum()) if not df_d_src.empty else 0.0
            tot_noc_d = float(df_d_src["recargo_nocturno"].sum()) if not df_d_src.empty else 0.0
            tot_bon_d = float(df_d_src["bonificaciones"].sum()) if not df_d_src.empty else 0.0
            tot_pat_d = float(df_d_src["aporte_patronal"].sum()) if not df_d_src.empty else 0.0
            tot_dev_d = float(df_d_src["total_devengado"].sum()) if not df_d_src.empty else 0.0
            tot_coste_d = round(tot_dev_d + tot_pat_d, 2)
            tot_neto_d = float(df_d_src["salario_neto"].sum()) if not df_d_src.empty else 0.0
            avg_ctc_d = round(tot_coste_d / n_emp_d, 2) if n_emp_d > 0 else 0.0

            def _delta_pill(actual_v, prev_v, es_pct=True):
                if prev_corrida is None or prev_v is None or float(prev_v) <= 0:
                    return "<span class='pay-delta-pill pay-delta-nt'>Base actual</span>"
                diff = float(actual_v) - float(prev_v)
                cls_d = "pay-delta-up" if diff >= 0 else "pay-delta-dn"
                if es_pct:
                    pct_v = (diff / float(prev_v)) * 100.0
                    return f"<span class='pay-delta-pill {cls_d}'>{pct_v:+.1f}% vs anterior</span>"
                return f"<span class='pay-delta-pill {cls_d}'>{int(round(diff)):+d} vs anterior</span>"

            prev_emp = float(prev_corrida["total_empleados"]) if prev_corrida is not None else None
            prev_cost = float(prev_corrida["total_coste_empresa"]) if prev_corrida is not None else None
            prev_net = float(prev_corrida["total_neto"]) if prev_corrida is not None else None
            prev_avg = (prev_cost / prev_emp) if (prev_cost and prev_emp and prev_emp > 0) else None

            def _render_kpi(col_k, ico_k, bg_k, lbl_k, val_k, sub_k, del_k):
                col_k.markdown(
                    '<div class="pay-kpi-card">'
                    f'<div class="pay-kpi-icon" style="background:{bg_k};">{ico_k}</div>'
                    '<div class="pay-kpi-body">'
                    f'<div class="pay-kpi-top"><span class="pay-kpi-lbl">{lbl_k}</span>{del_k}</div>'
                    f'<div class="pay-kpi-val">{val_k}</div>'
                    f'<div class="pay-kpi-sub">{_html_nom.escape(sub_k)}</div>'
                    '</div>'
                    '</div>',
                    unsafe_allow_html=True,
                )

            # ------------------------------------------------------------------
            # BLOQUE 1: 4 TARJETAS KPI EN CUADRÍCULA 2 × 2 (amplias y sin solapes)
            # ------------------------------------------------------------------
            k_r1_1, k_r1_2 = st.columns(2, gap="medium")
            _render_kpi(k_r1_1, "👥", "#16a34a", "Total Empleados", f"{n_emp_d}", "Plantilla activa en nómina", _delta_pill(n_emp_d, prev_emp, False))
            _render_kpi(k_r1_2, "💰", "#0284c7", "Coste Total de Nómina", _fmt_f(tot_coste_d), per_lbl_dash, _delta_pill(tot_coste_d, prev_cost, True))

            k_r2_1, k_r2_2 = st.columns(2, gap="medium")
            _render_kpi(k_r2_1, "💳", "#0d9488", "Salario Neto a Pagar", _fmt_f(tot_neto_d), per_lbl_dash, _delta_pill(tot_neto_d, prev_net, True))
            _render_kpi(k_r2_2, "📊", "#4f46e5", "Coste Promedio por Vigilante", _fmt_f(avg_ctc_d), "Coste laboral medio por colaborador", _delta_pill(avg_ctc_d, prev_avg, True))

            # ------------------------------------------------------------------
            # BLOQUE 2: RESUMEN DE COSTE SALARIAL (ANCHO COMPLETO — DONA + DESGLOSE)
            # ------------------------------------------------------------------
            with st.container(border=True):
                sh1, sh2 = st.columns([3.2, 0.9], vertical_alignment="center")
                sh1.markdown(
                    f"<div class='pay-sec-title'>Resumen de Coste Salarial — {_html_nom.escape(per_lbl_dash)}</div>",
                    unsafe_allow_html=True,
                )
                ver_como_cost = sh2.selectbox(
                    "Ver como", ["Monto", "Porcentaje"], key="pay_cost_view_mode", label_visibility="collapsed"
                )

                comp_items = [
                    ("Sueldo Base (Horas Ordinarias)", tot_base_d, "#2563eb"),
                    ("Horas Extras Laboradas", tot_ext_d, "#3b82f6"),
                    ("Recargos Nocturnos (22–06 h)", tot_noc_d, "#38bdf8"),
                    ("Bonificaciones Aprobadas", tot_bon_d, "#10b981"),
                    ("Aportes Patronales Empresa", tot_pat_d, "#8b5cf6"),
                ]
                dc1, dc2 = st.columns([1.0, 1.45], gap="large", vertical_alignment="center")
                with dc1:
                    vals_donut = [conv(v) for _, v, _ in comp_items]
                    if sum(vals_donut) <= 0:
                        vals_donut = [1.0] + [0.0] * (len(comp_items) - 1)
                    fig_don = go.Figure(
                        data=[
                            go.Pie(
                                labels=[lbl for lbl, _, _ in comp_items],
                                values=vals_donut,
                                hole=0.66,
                                marker=dict(colors=[c for _, _, c in comp_items], line=dict(color="#ffffff", width=2)),
                                textinfo="none",
                                hovertemplate="<b>%{label}</b><br>%{value:,.2f} " + moneda_sim + " (%{percent})<extra></extra>",
                            )
                        ]
                    )
                    fig_don.update_layout(
                        showlegend=False,
                        margin=dict(l=8, r=8, t=8, b=8),
                        height=245,
                        paper_bgcolor="#ffffff",
                        annotations=[
                            dict(
                                text=f"<b>{fmt_mon(tot_coste_d)}</b><br><span style='font-size:12px;color:#64748b;'>Coste Total</span>",
                                x=0.5, y=0.5, font_size=14, showarrow=False, font=dict(color="#0f172a"),
                            )
                        ],
                    )
                    st.plotly_chart(fig_don, use_container_width=True, config={"displayModeBar": False})

                with dc2:
                    rows_comp_h = []
                    denom_c = tot_coste_d if tot_coste_d > 0 else 1.0
                    for lbl_c, val_c, col_c in comp_items:
                        pct_c = (val_c / denom_c) * 100.0
                        if ver_como_cost == "Porcentaje":
                            val_txt = f"<b>{pct_c:.1f}%</b>"
                        else:
                            val_txt = f"<b>{fmt_mon(val_c)}</b><span class='pay-comp-pct'>{pct_c:.1f}%</span>"
                        rows_comp_h.append(
                            f"<div class='pay-comp-row'>"
                            f"<span class='pay-comp-name'><span class='pay-comp-dot' style='background:{col_c};'></span>{lbl_c}</span>"
                            f"<span class='pay-comp-vals'>{val_txt}</span>"
                            f"</div>"
                        )
                    st.markdown("".join(rows_comp_h), unsafe_allow_html=True)

            # ------------------------------------------------------------------
            # BLOQUE 3: CUMPLIMIENTO LEGAL (60%) + PROGRESO COMPROBANTES (40%)
            # ------------------------------------------------------------------
            r3_cl, r3_cp = st.columns([1.55, 1.0], gap="medium")

            with r3_cl:
                with st.container(border=True):
                    st.markdown(
                        f"<div class='pay-sec-title' style='margin-bottom:0.45rem;'>Cumplimiento Legal ({per_clave_dash})</div>",
                        unsafe_allow_html=True,
                    )
                    cl_df = sincronizar_cumplimiento_legal_periodo(
                        periodo_clave=per_clave_dash,
                        perfil_legal=perf_leg_act,
                        tot_afp=float(df_d_src["deduccion_ss_afp"].sum()) if not df_d_src.empty else 0.0,
                        tot_sfs=float(df_d_src["deduccion_salud_sfs"].sum()) if not df_d_src.empty else 0.0,
                        tot_isr=float(df_d_src["deduccion_isr_irpf"].sum()) if not df_d_src.empty else 0.0,
                        tot_patronal=tot_pat_d,
                    )
                    cl_rows_h = []
                    icos_cl = ["🏛️", "🏥", "🧾", "🛡️", "🎓"]
                    for idx_cl, (_, clr) in enumerate(cl_df.iterrows()):
                        es_pag = str(clr["estado"]) == "PAGADO"
                        pill_cl = "<span class='pay-pill-paid'>Pagado ✓</span>" if es_pag else "<span class='pay-pill-pend'>Pendiente ⏳</span>"
                        cl_rows_h.append(
                            f"<div class='pay-stat-row'>"
                            f"<div class='pay-stat-left'>"
                            f"<span class='pay-stat-ico'>{icos_cl[idx_cl % len(icos_cl)]}</span>"
                            f"<div style='min-width:0;'>"
                            f"<div style='font-weight:700; font-size:0.86rem; color:#0f172a;'>{_html_nom.escape(str(clr['etiqueta']))}</div>"
                            f"<div style='font-size:0.75rem; color:#64748b;'>{per_clave_dash} · <b>{fmt_mon(float(clr['monto_eur']))}</b></div>"
                            f"</div></div>{pill_cl}</div>"
                        )
                    st.markdown("".join(cl_rows_h), unsafe_allow_html=True)

                    if puede_gestionar_nom and not cl_df.empty:
                        st.markdown("<div style='height:0.45rem;'></div>", unsafe_allow_html=True)
                        cc_m1, cc_m2 = st.columns([1.75, 1.0], vertical_alignment="bottom")
                        cl_sel_id = cc_m1.selectbox(
                            "Obligación",
                            cl_df["id"].tolist(),
                            format_func=lambda cid: cl_df.loc[cl_df["id"] == cid, "etiqueta"].values[0],
                            key=f"pay_cl_sel_{per_clave_dash}",
                            label_visibility="collapsed",
                        )
                        cl_cur_est = str(cl_df.loc[cl_df["id"] == cl_sel_id, "estado"].values[0])
                        lbl_tog_cl = "✅ Marcar Pagado" if cl_cur_est != "PAGADO" else "⏳ Marcar Pendiente"
                        if cc_m2.button(lbl_tog_cl, key=f"pay_cl_tog_{per_clave_dash}", use_container_width=True):
                            actualizar_estado_cumplimiento_legal(int(cl_sel_id), cl_cur_est != "PAGADO", usuario_actual["username"])
                            st.rerun()

            with r3_cp:
                with st.container(border=True):
                    st.markdown(
                        "<div class='pay-sec-title' style='text-align:center; margin-bottom:0.35rem;'>Progreso de Comprobantes</div>",
                        unsafe_allow_html=True,
                    )
                    pct_comp = int(round((n_comp_gen / n_emp_d) * 100)) if n_emp_d > 0 else 0
                    fig_ring = go.Figure(
                        data=[
                            go.Pie(
                                values=[max(0, pct_comp), max(0, 100 - pct_comp)],
                                hole=0.75,
                                marker=dict(colors=["#22c55e", "#e2e8f0"]),
                                textinfo="none",
                                hoverinfo="skip",
                                sort=False,
                            )
                        ]
                    )
                    fig_ring.update_layout(
                        showlegend=False,
                        margin=dict(l=6, r=6, t=6, b=6),
                        height=195,
                        paper_bgcolor="#ffffff",
                        annotations=[
                            dict(
                                text=f"<b>{pct_comp}%</b><br><span style='font-size:12px;color:#64748b;'>{n_comp_gen} / {n_emp_d}<br>Generados</span>",
                                x=0.5, y=0.5, font_size=19, showarrow=False, font=dict(color="#0f172a"),
                            )
                        ],
                    )
                    st.plotly_chart(fig_ring, use_container_width=True, config={"displayModeBar": False})
                    st.markdown(
                        f"<div class='pay-ring-grid'>"
                        f"<div><div class='pay-ring-num'>{n_comp_gen}</div><div class='pay-ring-lbl'>Generados</div></div>"
                        f"<div><div class='pay-ring-num'>{n_comp_proc}</div><div class='pay-ring-lbl'>En revisión</div></div>"
                        f"<div><div class='pay-ring-num'>{n_comp_pend}</div><div class='pay-ring-lbl'>Sin iniciar</div></div>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                    if st.button("🧾 Ver Comprobantes", key="pay_dash_btn_comp", type="primary", use_container_width=True):
                        st.session_state["nom_subvista"] = "comprobantes" if es_corrida_cerrada else "procesar"
                        st.rerun()

            # ------------------------------------------------------------------
            # BLOQUE 4: RESUMEN DE DEDUCCIONES (ANCHO COMPLETO — BARRAS AMPLIAS)
            # ------------------------------------------------------------------
            with st.container(border=True):
                dh_b1, dh_b2 = st.columns([3.2, 0.9], vertical_alignment="center")
                dh_b1.markdown(
                    f"<div class='pay-sec-title'>Resumen de Deducciones — {_html_nom.escape(per_lbl_dash)}</div>",
                    unsafe_allow_html=True,
                )
                ver_como_ded = dh_b2.selectbox(
                    "Ver deducciones como", ["Monto", "Porcentaje"], key="pay_ded_view_mode", label_visibility="collapsed"
                )

                ded_series = [
                    (perf_meta["lbl_afp_ss"].split("(")[0].strip(), float(df_d_src["deduccion_ss_afp"].sum()) if not df_d_src.empty else 0.0),
                    (perf_meta["lbl_isr_irpf"].split("(")[0].strip(), float(df_d_src["deduccion_isr_irpf"].sum()) if not df_d_src.empty else 0.0),
                    (perf_meta["lbl_sfs_salud"].split("(")[0].strip(), float(df_d_src["deduccion_salud_sfs"].sum()) if not df_d_src.empty else 0.0),
                    ("Anticipos", float(df_d_src["descuento_anticipos"].sum()) if not df_d_src.empty else 0.0),
                    ("Préstamos", float(df_d_src["descuento_prestamos"].sum()) if not df_d_src.empty else 0.0),
                    ("Desc. Autorizados", float(df_d_src["descuentos_autorizados"].sum()) if not df_d_src.empty else 0.0),
                ]
                tot_ded_bar = sum(v for _, v in ded_series)
                x_ded = [k for k, _ in ded_series]
                if ver_como_ded == "Porcentaje":
                    y_ded = [round((v / tot_ded_bar) * 100.0, 1) if tot_ded_bar > 0 else 0.0 for _, v in ded_series]
                    txt_ded = [f"<b>{v:.1f}%</b>" for v in y_ded]
                    y_tit_d = "% del total deducido"
                else:
                    y_ded = [conv(v) for _, v in ded_series]
                    txt_ded = [f"<b>{v:,.2f} {moneda_sim}</b>" for v in y_ded]
                    y_tit_d = f"Importe ({moneda_sim})"

                fig_ded = go.Figure(
                    data=[
                        go.Bar(
                            x=x_ded,
                            y=y_ded,
                            width=0.48,
                            text=txt_ded,
                            textposition="outside",
                            textfont=dict(color="#0f172a", size=12),
                            marker=dict(color="#0284c7", line=dict(color="#0369a1", width=1)),
                            hovertemplate="<b>%{x}</b><br>%{y:,.2f}<extra></extra>",
                        )
                    ]
                )
                max_yd = max(1.0, max(y_ded) * 1.28) if y_ded else 10.0
                fig_ded.update_layout(
                    height=275,
                    margin=dict(l=55, r=20, t=22, b=36),
                    plot_bgcolor="#ffffff",
                    paper_bgcolor="#ffffff",
                    xaxis=dict(tickfont=dict(color="#0f172a", size=12), tickangle=0, showgrid=False),
                    yaxis=dict(title=y_tit_d, tickfont=dict(color="#334155", size=12), gridcolor="#e2e8f0", range=[0, max_yd]),
                )
                try:
                    fig_ded.update_layout(barcornerradius=10)
                except Exception:
                    pass
                st.plotly_chart(fig_ded, use_container_width=True, config={"displayModeBar": False})

            # ------------------------------------------------------------------
            # BLOQUE 5: HISTORIAL DE NÓMINAS RECIENTES (ANCHO COMPLETO)
            # ------------------------------------------------------------------
            with st.container(border=True):
                st.markdown("<div class='pay-sec-title' style='margin-bottom:0.5rem;'>Historial de Nóminas Recientes</div>", unsafe_allow_html=True)
                if corridas_df.empty:
                    st.info("Aún no se ha emitido ninguna nómina definitiva. Ve a **🧮 Procesar Nómina y Pre-Cierre** para cerrar el primer período.")
                else:
                    v_hist = corridas_df.head(10).copy()
                    v_hist["Coste Total"] = v_hist["total_coste_empresa"].apply(_fmt_f)
                    v_hist["Neto Pagado"] = v_hist["total_neto"].apply(_fmt_f)
                    v_hist["Estado"] = v_hist["estado"].map({"COMPLETADA": "✅ Completada", "BORRADOR": "📝 Borrador"}).fillna(v_hist["estado"])
                    v_hist["Cerrada El"] = v_hist["fecha_cierre"].apply(lambda x: str(x)[:10] if pd.notna(x) else "—")
                    st.dataframe(
                        v_hist[["codigo", "periodo_nombre", "frecuencia", "total_empleados", "Coste Total", "Neto Pagado", "Estado", "Cerrada El"]].rename(
                            columns={"codigo": "Código", "periodo_nombre": "Período", "frecuencia": "Frecuencia", "total_empleados": "Empleados"}
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )

        elif nom_subvista == "procesar":
            st.subheader("Procesamiento de Nómina y Auditoría de Pre-Cierre")
            with st.container(border=True):
                pn1, pn2, pn3, pn4 = st.columns([1.0, 1.0, 1.0, 1.1])
                nom_anio = pn1.number_input("Año", 2024, 2035, hoy_nom.year, 1, key="nom_proc_anio")
                nom_mes = pn2.selectbox(
                    "Mes", list(range(1, 13)), index=hoy_nom.month - 1,
                    format_func=lambda m: MESES_LARGO_ES[m], key="nom_proc_mes",
                )
                nom_freq = pn3.selectbox("Frecuencia", ["Mensual", "Quincenal Q1 (1–15)", "Quincenal Q2 (16–fin)", "Personalizado"], key="nom_proc_freq")
                ult_dm = _cal_nom.monthrange(int(nom_anio), int(nom_mes))[1]
                if nom_freq == "Mensual":
                    f_ini_p, f_fin_p = date(int(nom_anio), int(nom_mes), 1), date(int(nom_anio), int(nom_mes), ult_dm)
                elif nom_freq == "Quincenal Q1 (1–15)":
                    f_ini_p, f_fin_p = date(int(nom_anio), int(nom_mes), 1), date(int(nom_anio), int(nom_mes), 15)
                elif nom_freq == "Quincenal Q2 (16–fin)":
                    f_ini_p, f_fin_p = date(int(nom_anio), int(nom_mes), 16), date(int(nom_anio), int(nom_mes), ult_dm)
                else:
                    dp1, dp2 = st.columns(2)
                    f_ini_p = dp1.date_input("Desde", value=d_ini_mes_act, key="nom_proc_d1")
                    f_fin_p = dp2.date_input("Hasta", value=d_fin_mes_act, min_value=f_ini_p, key="nom_proc_d2")

                per_clave_p = f"{int(nom_anio):04d}-{int(nom_mes):02d}"
                per_nombre_p = pn4.text_input(
                    "Nombre del período",
                    value=f"{MESES_LARGO_ES[int(nom_mes)]} {int(nom_anio)}" + ("" if nom_freq == "Mensual" else f" · {nom_freq.split()[1]}"),
                    key=f"nom_proc_lbl_{per_clave_p}_{nom_freq}",
                )

            pre_chk = verificar_pre_cierre_nomina(f_ini_p, f_fin_p)
            st.markdown("### 🔒 1. Validación Obligatoria de Pre-Cierre")
            va1, va2 = st.columns(2, gap="medium")
            with va1:
                with st.container(border=True):
                    if pre_chk["bloqueos_asistencia"] == 0:
                        st.success("✅ **Novedades de Asistencia:** 0 turnos abiertos, 0 correcciones pendientes y 0 alertas sin gestionar.")
                    else:
                        st.error(
                            f"🚫 **{pre_chk['bloqueos_asistencia']} bloqueo(s) en Asistencia:**\n"
                            f"- Turnos abiertos sin cerrar: **{len(pre_chk['turnos_abiertos'])}**\n"
                            f"- Correcciones de ponche pendientes: **{len(pre_chk['correcciones_pendientes'])}**\n"
                            f"- Alertas de ausencia activas: **{len(pre_chk['alertas_ausencia_activas'])}**"
                        )
                        if permisos.get("marcaje_movil", False):
                            if st.button("⏱️ Ir a resolver en Asistencia y Ponche", key="nom_go_fix_att", use_container_width=True):
                                st.session_state["modulo_key"] = "marcaje_movil"
                                st.rerun()
            with va2:
                with st.container(border=True):
                    if pre_chk["bloqueos_extraordinarios"] == 0:
                        st.success("✅ **Pagos Extraordinarios y Anticipos:** 0 bonos/descuentos pendientes y 0 solicitudes de anticipo/préstamo sin resolver.")
                    else:
                        st.error(
                            f"🚫 **{pre_chk['bloqueos_extraordinarios']} bloqueo(s) en Pagos Extraordinarios:**\n"
                            f"- Bonificaciones / descuentos pendientes: **{len(pre_chk['novedades_pendientes'])}**\n"
                            f"- Anticipos / préstamos pendientes de aprobar: **{len(pre_chk['anticipos_pendientes'])}**"
                        )
                        bf1, bf2 = st.columns(2)
                        if bf1.button("💳 Revisar Anticipos", key="nom_go_fix_ant", use_container_width=True):
                            st.session_state["nom_subvista"] = "anticipos"
                            st.rerun()
                        if bf2.button("🎁 Revisar Bonos/Desc.", key="nom_go_fix_nov", use_container_width=True):
                            st.session_state["nom_subvista"] = "novedades"
                            st.rerun()

            st.markdown("### 📋 2. Pre-Liquidación Detallada por Vigilante")
            df_pre_nom = previsualizar_calculo_nomina(f_ini_p, f_fin_p, nom_freq, cfg_portal)
            if df_pre_nom.empty or float(df_pre_nom["total_devengado"].sum()) <= 0:
                st.warning("No hay turnos cerrados en este rango de fechas. Cierra turnos en Asistencia o amplía el rango.")
            else:
                mk1, mk2, mk3, mk4 = st.columns(4)
                mk1.metric("Total Devengado (Bruto)", _fmt_f(float(df_pre_nom["total_devengado"].sum())))
                mk2.metric("Total Deducciones", _fmt_f(float(df_pre_nom["total_deducciones"].sum())))
                mk3.metric("💵 Salario Neto Total", _fmt_f(float(df_pre_nom["salario_neto"].sum())))
                mk4.metric("Aporte Patronal Empresa", _fmt_f(float(df_pre_nom["aporte_patronal"].sum())))

                v_pre = df_pre_nom.copy()
                v_pre["Legales"] = (
                    v_pre["deduccion_ss_afp"] + v_pre["deduccion_salud_sfs"]
                    + v_pre["deduccion_isr_irpf"] + v_pre["otras_deducciones_legales"]
                )
                for col_m in [
                    "sueldo_base", "pago_horas_extra", "recargo_nocturno", "bonificaciones",
                    "Legales", "descuentos_autorizados", "descuento_anticipos",
                    "descuento_prestamos", "salario_neto",
                ]:
                    v_pre[col_m] = v_pre[col_m].apply(_fmt_f)

                st.dataframe(
                    v_pre[
                        [
                            "codigo_empleado", "nombre_empleado", "dias_trabajados",
                            "horas_ordinarias", "horas_extra", "horas_nocturnas",
                            "sueldo_base", "pago_horas_extra", "recargo_nocturno", "bonificaciones",
                            "Legales", "descuentos_autorizados", "descuento_anticipos",
                            "descuento_prestamos", "salario_neto",
                        ]
                    ].rename(
                        columns={
                            "codigo_empleado": "Código", "nombre_empleado": "Vigilante",
                            "dias_trabajados": "Días", "horas_ordinarias": "H. Ord.",
                            "horas_extra": "H. Ext.", "horas_nocturnas": "H. Noc.",
                            "sueldo_base": "Sueldo Base", "pago_horas_extra": "H. Extras",
                            "recargo_nocturno": "Rec. Noct.", "bonificaciones": "Bonos",
                            "descuentos_autorizados": "Desc. Aut.", "descuento_anticipos": "Anticipos",
                            "descuento_prestamos": "Préstamos", "salario_neto": "Neto a Pagar",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

                if puede_gestionar_nom:
                    with st.container(border=True):
                        st.markdown("**🔐 3. Confirmación Obligatoria y Emisión de Nómina Definitiva**")
                        chk_rev_asist = st.checkbox(
                            "☑️ He revisado y validado todas las novedades de asistencia (turnos, tardanzas, ausencias y horas extra) de este período.",
                            value=False,
                            key="nom_chk_asist_ok",
                        )
                        chk_rev_extra = st.checkbox(
                            "☑️ He revisado y aprobado los pagos extraordinarios (bonificaciones, recargos, descuentos autorizados, anticipos y préstamos).",
                            value=False,
                            key="nom_chk_extra_ok",
                        )
                        notas_cierre_nom = st.text_input("Notas del cierre de nómina (opcional)", placeholder="Ej. Dispersión bancaria programada para el día 30", key="nom_notas_cierre")

                        habilitado_cerrar = pre_chk["sin_bloqueos"] and chk_rev_asist and chk_rev_extra
                        if not pre_chk["sin_bloqueos"]:
                            st.warning("🔒 El botón de emisión definitiva permanece bloqueado hasta resolver todos los pendientes de Asistencia y Pagos Extraordinarios indicados arriba.")
                        elif not (chk_rev_asist and chk_rev_extra):
                            st.info("Marca ambas casillas de confirmación para desbloquear la emisión de la nómina definitiva.")

                        if st.button(
                            "🔒 Generar Nómina Definitiva y Comprobantes de Pago",
                            key="btn_emitir_nomina_def",
                            type="primary",
                            disabled=(not habilitado_cerrar),
                            use_container_width=True,
                        ):
                            ok_gn, msg_gn, new_nid = generar_nomina_definitiva(
                                periodo_nombre=per_nombre_p,
                                periodo_clave=per_clave_p,
                                fecha_ini=f_ini_p,
                                fecha_fin=f_fin_p,
                                frecuencia=nom_freq,
                                cfg=cfg_portal,
                                asistencia_revisada=chk_rev_asist,
                                pagos_extra_revisados=chk_rev_extra,
                                revisado_por=usuario_actual["nombre_completo"],
                                notas=notas_cierre_nom,
                            )
                            if ok_gn:
                                st.session_state["nom_subvista"] = "comprobantes"
                                st.session_state["nom_comp_sel_id"] = int(new_nid)
                                st.success(msg_gn)
                                st.rerun()
                            else:
                                st.error(msg_gn)

        elif nom_subvista == "anticipos":
            st.subheader("Control de Anticipos de Salario y Préstamos a Empleados")
            aprob_ant = anticipos_df[anticipos_df["estado"] == "APROBADO"] if not anticipos_df.empty else pd.DataFrame()
            tot_otorg = float(anticipos_df[anticipos_df["estado"].isin(["APROBADO", "SALDADO"])]["monto_total_eur"].sum()) if not anticipos_df.empty else 0.0
            tot_recup = float(anticipos_df[anticipos_df["estado"].isin(["APROBADO", "SALDADO"])]["monto_pagado_eur"].sum()) if not anticipos_df.empty else 0.0
            tot_saldo = float(aprob_ant["saldo_pendiente_eur"].sum()) if not aprob_ant.empty else 0.0

            ak1, ak2, ak3, ak4 = st.columns(4)
            ak1.metric("Total Otorgado", _fmt_f(tot_otorg))
            ak2.metric("Total Recuperado", _fmt_f(tot_recup))
            ak3.metric("💳 Saldo Pendiente Total", _fmt_f(tot_saldo))
            ak4.metric("⏳ Por Aprobar", n_ant_pend)

            if puede_gestionar_nom and n_ant_pend > 0:
                st.markdown(f"**⏳ Solicitudes Pendientes de Aprobación ({n_ant_pend})**")
                for _, ar in anticipos_df[anticipos_df["estado"] == "PENDIENTE"].iterrows():
                    aid = int(ar["id"])
                    m_mon = conv(float(ar["monto_total_eur"]))
                    with st.container(border=True):
                        st.markdown(
                            f"**{ar['codigo']} · {ar['codigo_empleado']} — {ar['nombre_empleado']}** · "
                            f"`{'Préstamo' if ar['tipo'] == 'PRESTAMO' else 'Anticipo'}` · "
                            f"Monto: **{fmt_mon(float(ar['monto_total_eur']))}** · Motivo: *{ar['motivo']}*"
                        )
                        aa1, aa2, aa3, aa4, aa5 = st.columns([0.85, 1.0, 1.4, 0.85, 0.85], vertical_alignment="bottom")
                        c_apr = aa1.number_input("Cuotas", 1, 36, int(ar["num_cuotas"]), 1, key=f"apr_c_{aid}")
                        cuota_sug_m = round(m_mon / max(1, int(c_apr)), 2)
                        cf_apr = aa2.number_input(f"Cuota ({moneda_sim})", 0.5, max(1.0, m_mon), float(cuota_sug_m), 1.0, key=f"apr_cf_{aid}")
                        nt_apr = aa3.text_input("Nota de aprobación", placeholder="Ej. Se descontará en 2 quincenas", key=f"apr_nt_{aid}")
                        if aa4.button("✅ Aprobar", key=f"btn_apr_ant_{aid}", type="primary", use_container_width=True):
                            ok_r, msg_r = resolver_anticipo_prestamo(aid, True, int(c_apr), round(cf_apr / moneda_tasa, 2), nt_apr, usuario_actual["nombre_completo"])
                            if ok_r:
                                st.success(msg_r)
                                st.rerun()
                        if aa5.button("❌ Rechazar", key=f"btn_rej_ant_{aid}", use_container_width=True):
                            resolver_anticipo_prestamo(aid, False, 1, 0.0, nt_apr or "Rechazado por Finanzas", usuario_actual["nombre_completo"])
                            st.warning("Solicitud rechazada.")
                            st.rerun()

            if puede_gestionar_nom:
                with st.container(border=True):
                    st.markdown("**➕ Registrar Nuevo Anticipo de Salario o Préstamo**")
                    _mostrar_aviso_form("form_fin_nuevo_anticipo")
                    _r_form_fin_nuevo_anticipo = _form_rev("form_fin_nuevo_anticipo")
                    with st.form(f"form_fin_nuevo_anticipo_{_r_form_fin_nuevo_anticipo}"):
                        na1, na2, na3, na4 = st.columns([1.4, 0.95, 1.0, 0.85])
                        na_emp = na1.selectbox(
                            "Empleado *",
                            empleados_df["id"].tolist(),
                            format_func=lambda x: f"{empleados_df.loc[empleados_df['id'] == x, 'codigo'].values[0]} — {empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}",
                        )
                        na_tipo = na2.selectbox("Tipo *", ["ANTICIPO", "PRESTAMO"], format_func=lambda x: "Anticipo de salario" if x == "ANTICIPO" else "Préstamo")
                        na_monto = na3.number_input(f"Monto total ({moneda_sim}) *", 1.0, 2000000.0, max(10.0, round(conv(77.52), 0)), 10.0)
                        na_cuotas = na4.number_input("N.º de cuotas *", 1, 36, 2, 1)

                        na5, na6, na7 = st.columns([1.0, 1.8, 0.95], vertical_alignment="bottom")
                        na_cuota_fija = na5.number_input(f"Cuota fija ({moneda_sim}, 0=auto)", 0.0, 2000000.0, 0.0, 5.0)
                        na_mot = na6.text_input("Motivo / Plan de descuento *", placeholder="Ej. Adelanto RD$5,000 a descontar en 2 cuotas de RD$2,500")
                        na_apr_dir = na7.checkbox("Aprobar inmediatamente", value=True)

                        if st.form_submit_button("💾 Guardar Anticipo / Préstamo", type="primary", use_container_width=True):
                            m_eur = round(na_monto / moneda_tasa, 2)
                            cf_eur = round(na_cuota_fija / moneda_tasa, 2) if na_cuota_fija > 0 else round(m_eur / max(1, int(na_cuotas)), 2)
                            ok_na, msg_na = crear_anticipo_prestamo(
                                empleado_id=int(na_emp), tipo=na_tipo, monto_total_eur=m_eur,
                                num_cuotas=int(na_cuotas), cuota_fija_eur=cf_eur, motivo=na_mot,
                                solicitado_por=usuario_actual["nombre_completo"],
                                aprobar_directo=na_apr_dir, aprobado_por=usuario_actual["nombre_completo"],
                            )
                            if ok_na:
                                _reset_form_y_avisar("form_fin_nuevo_anticipo", msg_na)
                                st.rerun()
                            else:
                                st.error(msg_na)

            if anticipos_df.empty:
                st.info("No hay anticipos ni préstamos registrados.")
            else:
                v_ap = anticipos_df.copy()
                v_ap["Tipo"] = v_ap["tipo"].map({"ANTICIPO": "Anticipo", "PRESTAMO": "Préstamo"})
                v_ap["Monto Total"] = v_ap["monto_total_eur"].apply(_fmt_f)
                v_ap["Cuota"] = v_ap["cuota_fija_eur"].apply(_fmt_f)
                v_ap["Pagado"] = v_ap["monto_pagado_eur"].apply(_fmt_f)
                v_ap["Saldo Pendiente"] = v_ap["saldo_pendiente_eur"].apply(_fmt_f)
                v_ap["Estado"] = v_ap["estado"].map({
                    "PENDIENTE": "⏳ Pendiente", "APROBADO": "🟢 Activo", "SALDADO": "✅ Saldado", "RECHAZADO": "❌ Rechazado"
                }).fillna(v_ap["estado"])
                st.dataframe(
                    v_ap[["codigo", "codigo_empleado", "nombre_empleado", "Tipo", "Monto Total", "num_cuotas", "Cuota", "Pagado", "Saldo Pendiente", "Estado", "motivo"]].rename(
                        columns={"codigo": "Código", "codigo_empleado": "Emp.", "nombre_empleado": "Empleado", "num_cuotas": "Cuotas", "motivo": "Motivo"}
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

                if not aprob_ant.empty and puede_gestionar_nom:
                    with st.container(border=True):
                        st.markdown("**💵 Registrar Abono Extraordinario / Consultar Historial de Descuentos**")
                        am1, am2, am3, am4 = st.columns([1.6, 0.9, 1.3, 0.9], vertical_alignment="bottom")
                        ab_id = am1.selectbox(
                            "Anticipo / Préstamo activo",
                            aprob_ant["id"].tolist(),
                            format_func=lambda x: (
                                f"{aprob_ant.loc[aprob_ant['id'] == x, 'codigo'].values[0]} — "
                                f"{aprob_ant.loc[aprob_ant['id'] == x, 'nombre_empleado'].values[0]} "
                                f"(Saldo: {fmt_mon(float(aprob_ant.loc[aprob_ant['id'] == x, 'saldo_pendiente_eur'].values[0]))})"
                            ),
                            key="ant_abono_sel",
                        )
                        sal_max_m = max(0.01, conv(float(aprob_ant.loc[aprob_ant["id"] == ab_id, "saldo_pendiente_eur"].values[0])))
                        ab_monto = am2.number_input(f"Abono ({moneda_sim})", 0.01, float(sal_max_m), min(float(sal_max_m), round(sal_max_m / 2.0, 2) or float(sal_max_m)), 5.0, key="ant_abono_m")
                        ab_nota = am3.text_input("Referencia / Nota", placeholder="Ej. Abono en efectivo en oficina", key="ant_abono_nt")
                        if am4.button("Registrar Abono", key="btn_exec_abono_ant", type="primary", use_container_width=True):
                            ok_ab, msg_ab = registrar_abono_manual_anticipo(int(ab_id), round(ab_monto / moneda_tasa, 2), ab_nota, usuario_actual["nombre_completo"])
                            if ok_ab:
                                st.success(msg_ab)
                                st.rerun()
                            else:
                                st.error(msg_ab)
                        movs_df = cargar_movimientos_anticipo(int(ab_id))
                        if not movs_df.empty:
                            mv_v = movs_df.copy()
                            mv_v["Fecha"] = mv_v["fecha"].apply(formatear_fecha_hora_legible)
                            mv_v["Descontado"] = mv_v["monto_eur"].apply(_fmt_f)
                            mv_v["Saldo Restante"] = mv_v["saldo_resultante_eur"].apply(_fmt_f)
                            st.dataframe(mv_v[["Fecha", "Descontado", "Saldo Restante", "nota", "registrado_por"]].rename(columns={"nota": "Detalle", "registrado_por": "Registrado por"}), use_container_width=True, hide_index=True)

        elif nom_subvista == "novedades":
            st.subheader("Bonificaciones y Descuentos Autorizados por Período")
            if puede_gestionar_nom:
                with st.container(border=True):
                    st.markdown("**➕ Registrar Bonificación o Descuento Autorizado**")
                    _mostrar_aviso_form("form_nom_novedad")
                    _r_form_nom_novedad = _form_rev("form_nom_novedad")
                    with st.form(f"form_nom_novedad_{_r_form_nom_novedad}"):
                        nv1, nv2, nv3, nv4 = st.columns([1.35, 1.0, 1.0, 0.9])
                        nv_emp = nv1.selectbox(
                            "Empleado *",
                            empleados_df["id"].tolist(),
                            format_func=lambda x: f"{empleados_df.loc[empleados_df['id'] == x, 'codigo'].values[0]} — {empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}",
                        )
                        nv_tipo = nv2.selectbox("Tipo *", ["BONIFICACION", "DESCUENTO"], format_func=lambda x: "🎁 Bonificación" if x == "BONIFICACION" else "➖ Descuento autorizado")
                        nv_monto = nv3.number_input(f"Monto ({moneda_sim}) *", 0.5, 500000.0, max(5.0, round(conv(25.0), 0)), 5.0)
                        nv_fecha = nv4.date_input("Fecha efectiva", value=hoy_nom)

                        nv5, nv6, nv7 = st.columns([1.2, 1.5, 0.9], vertical_alignment="bottom")
                        nv_conc = nv5.text_input("Concepto *", placeholder="Ej. Bono puntualidad / Reposición uniforme")
                        nv_mot = nv6.text_input("Justificación / Autorización", placeholder="Ej. Autorizado por Gerencia de Operaciones")
                        nv_apr = nv7.checkbox("Aprobar ahora", value=True)
                        if st.form_submit_button("💾 Guardar Novedad de Nómina", type="primary", use_container_width=True):
                            ok_nv, msg_nv = crear_nomina_novedad(
                                int(nv_emp), nv_fecha, nv_tipo, nv_conc, round(nv_monto / moneda_tasa, 2),
                                nv_mot, usuario_actual["username"], aprobar_directo=nv_apr, aprobado_por=usuario_actual["nombre_completo"],
                            )
                            if ok_nv:
                                _reset_form_y_avisar("form_nom_novedad", msg_nv)
                                st.rerun()
                            else:
                                st.error(msg_nv)

            if puede_gestionar_nom and n_nov_pend > 0:
                st.markdown(f"**⏳ Novedades Pendientes de Aprobación ({n_nov_pend})**")
                for _, nr in novedades_df[novedades_df["estado"] == "PENDIENTE"].iterrows():
                    nid = int(nr["id"])
                    with st.container(border=True):
                        c1_n, c2_n, c3_n = st.columns([2.6, 0.8, 0.8], vertical_alignment="center")
                        c1_n.markdown(
                            f"**{nr['codigo_empleado']} — {nr['nombre_empleado']}** · "
                            f"`{'🎁 Bono' if nr['tipo'] == 'BONIFICACION' else '➖ Descuento'}` · "
                            f"**{nr['concepto']}** ({fmt_mon(float(nr['monto_eur']))}) · Fecha: `{nr['fecha']}`"
                        )
                        if c2_n.button("✅ Aprobar", key=f"nv_apr_{nid}", type="primary", use_container_width=True):
                            resolver_nomina_novedad(nid, True, usuario_actual["nombre_completo"])
                            st.rerun()
                        if c3_n.button("❌ Rechazar", key=f"nv_rej_{nid}", use_container_width=True):
                            resolver_nomina_novedad(nid, False, usuario_actual["nombre_completo"])
                            st.rerun()

            if novedades_df.empty:
                st.info("No hay bonificaciones ni descuentos autorizados registrados.")
            else:
                v_nv = novedades_df.copy()
                v_nv["Tipo"] = v_nv["tipo"].map({"BONIFICACION": "🎁 Bonificación", "DESCUENTO": "➖ Descuento"})
                v_nv["Importe"] = v_nv["monto_eur"].apply(_fmt_f)
                v_nv["Estado"] = v_nv["estado"].map({"PENDIENTE": "⏳ Pendiente", "APROBADA": "🟢 Aprobada (lista)", "APLICADA": "✅ Aplicada en nómina", "RECHAZADA": "❌ Rechazada"}).fillna(v_nv["estado"])
                st.dataframe(
                    v_nv[["fecha", "codigo_empleado", "nombre_empleado", "Tipo", "concepto", "Importe", "Estado", "motivo", "aprobado_por"]].rename(
                        columns={"fecha": "Fecha", "codigo_empleado": "Código", "nombre_empleado": "Empleado", "concepto": "Concepto", "motivo": "Motivo", "aprobado_por": "Aprobado por"}
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

        elif nom_subvista == "comprobantes":
            st.subheader("Comprobantes de Pago Oficiales (PDF) e Historial de Nóminas")
            if corridas_df.empty:
                st.info("Aún no existen nóminas cerradas. Genera una en **🧮 Procesar Nómina y Pre-Cierre**.")
            else:
                ids_cor = corridas_df["id"].tolist()
                prev_sel_c = st.session_state.get("nom_comp_sel_id")
                idx_c_def = ids_cor.index(prev_sel_c) if prev_sel_c in ids_cor else 0
                sel_cor_id = st.selectbox(
                    "Selecciona la corrida de nómina",
                    ids_cor,
                    index=idx_c_def,
                    format_func=lambda cid: (
                        f"{corridas_df.loc[corridas_df['id'] == cid, 'periodo_nombre'].values[0]} — "
                        f"{corridas_df.loc[corridas_df['id'] == cid, 'codigo'].values[0]} "
                        f"({int(corridas_df.loc[corridas_df['id'] == cid, 'total_empleados'].values[0])} empleados)"
                    ),
                    key="nom_comp_corrida_sel",
                )
                corr_r = corridas_df.loc[corridas_df["id"] == sel_cor_id].iloc[0]
                det_cor_df = cargar_nomina_detalle(nomina_id=int(sel_cor_id))
                mon_c = str(corr_r["moneda_codigo"])
                sim_c = MONEDAS_DISPONIBLES.get(mon_c, MONEDAS_DISPONIBLES["EUR"])["simbolo"]
                tasa_c = float(corr_r["tasa_aplicada"] or moneda_tasa)

                def _mc_c(v_eur):
                    return round(float(v_eur or 0.0) * tasa_c, 2)

                st.info(
                    f"📄 **{corr_r['codigo']}** ({corr_r['periodo_nombre']}) · "
                    f"Rango: `{corr_r['fecha_inicio']}` al `{corr_r['fecha_fin']}` · "
                    f"Revisado por: **{corr_r['revisado_por']}** · "
                    f"Neto Total: **{_mc_c(corr_r['total_neto']):,.2f} {sim_c}**"
                )

                zip_buf = _io_nom.BytesIO()
                pdfs_por_emp = {}
                for _, dr in det_cor_df.iterrows():
                    sal_e = saldo_pendiente_anticipos_empleado(int(dr["empleado_id"]))
                    p_bytes = generar_comprobante_pago_pdf_bytes(
                        codigo_nomina=str(corr_r["codigo"]),
                        periodo_nombre=str(corr_r["periodo_nombre"]),
                        fecha_emision=str(corr_r["fecha_cierre"] or date.today().isoformat())[:10],
                        empresa_emisora="SERVIP SECURITY",
                        empleado_codigo=str(dr["codigo_empleado"]),
                        empleado_nombre=str(dr["nombre_empleado"]),
                        empleado_cedula=str(dr.get("cedula_empleado") or ""),
                        empleado_cargo=str(dr.get("cargo_empleado") or "Vigilante de Seguridad"),
                        banco_nombre=str(dr.get("banco_snapshot") or ""),
                        cuenta_bancaria=str(dr.get("cuenta_snapshot") or ""),
                        dias_trabajados=int(dr["dias_trabajados"]),
                        horas_ordinarias=float(dr["horas_ordinarias"]),
                        horas_extra=float(dr["horas_extra"]),
                        horas_nocturnas=float(dr["horas_nocturnas"]),
                        sueldo_base=_mc_c(dr["sueldo_base"]),
                        pago_horas_extra=_mc_c(dr["pago_horas_extra"]),
                        recargo_nocturno=_mc_c(dr["recargo_nocturno"]),
                        bonificaciones=_mc_c(dr["bonificaciones"]),
                        total_devengado=_mc_c(dr["total_devengado"]),
                        deduccion_ss_afp=_mc_c(dr["deduccion_ss_afp"]),
                        deduccion_salud_sfs=_mc_c(dr["deduccion_salud_sfs"]),
                        deduccion_isr_irpf=_mc_c(dr["deduccion_isr_irpf"]),
                        otras_deducciones_legales=_mc_c(dr["otras_deducciones_legales"]),
                        descuentos_autorizados=_mc_c(dr["descuentos_autorizados"]),
                        descuento_anticipos=_mc_c(dr["descuento_anticipos"]),
                        descuento_prestamos=_mc_c(dr["descuento_prestamos"]),
                        total_deducciones=_mc_c(dr["total_deducciones"]),
                        salario_neto=_mc_c(dr["salario_neto"]),
                        saldo_pendiente_anticipos=_mc_c(sal_e),
                        moneda_simbolo=sim_c,
                        moneda_codigo=mon_c,
                        perfil_legal=str(corr_r["perfil_legal"]),
                    )
                    pdfs_por_emp[int(dr["id"])] = p_bytes
                with _zip_nom.ZipFile(zip_buf, "w", compression=_zip_nom.ZIP_DEFLATED) as zf_c:
                    for _, dr in det_cor_df.iterrows():
                        zf_c.writestr(f"Comprobante_{corr_r['codigo']}_{dr['codigo_empleado']}.pdf", pdfs_por_emp[int(dr["id"])])
                st.download_button(
                    f"📦 Descargar Todos los Comprobantes ({len(det_cor_df)} PDFs en ZIP)",
                    data=zip_buf.getvalue(),
                    file_name=f"Comprobantes_{corr_r['codigo']}.zip",
                    mime="application/zip",
                    type="primary",
                    use_container_width=True,
                )

                for _, dr in det_cor_df.iterrows():
                    with st.container(border=True):
                        c1_p, c2_p, c3_p = st.columns([2.2, 1.3, 1.0], vertical_alignment="center")
                        c1_p.markdown(
                            f"**{dr['codigo_empleado']} — {dr['nombre_empleado']}** · "
                            f"<small style='color:#64748b;'>Banco: {dr.get('banco_snapshot') or '—'} {dr.get('cuenta_snapshot') or ''}</small><br>"
                            f"<small>Días: {int(dr['dias_trabajados'])} · Devengado: {_mc_c(dr['total_devengado']):,.2f} {sim_c} · "
                            f"Deducciones: -{_mc_c(dr['total_deducciones']):,.2f} {sim_c} "
                            f"(Ant/Prést: -{_mc_c(dr['descuento_anticipos'] + dr['descuento_prestamos']):,.2f} {sim_c})</small>",
                            unsafe_allow_html=True,
                        )
                        c2_p.markdown(
                            f"<div style='text-align:right; font-size:1.05rem; font-weight:800; color:#15803d;'>"
                            f"Neto: {_mc_c(dr['salario_neto']):,.2f} {sim_c}</div>",
                            unsafe_allow_html=True,
                        )
                        c3_p.download_button(
                            "⬇️ PDF",
                            data=pdfs_por_emp[int(dr["id"])],
                            file_name=f"Comprobante_{corr_r['codigo']}_{dr['codigo_empleado']}.pdf",
                            mime="application/pdf",
                            key=f"fin_dl_comp_{dr['id']}",
                            use_container_width=True,
                        )


    # ==========================================================================
    # SUBVISTA 3: GASTOS OPERATIVOS, CUENTAS POR PAGAR (CxP) Y PRESUPUESTO
    # ==========================================================================
    elif fin_subvista == "gastos_cxp":
        tg_1, tg_2, tg_3 = st.tabs([
            "💸 Registro y Control de Gastos",
            f"📌 Cuentas por Pagar ({n_cxp_venc} venc.)",
            "🎯 Presupuesto vs. Gastos Reales",
        ])

        with tg_1:
            if puede_editar_ctb:
                with st.expander("➕ Registrar nuevo gasto operativo", expanded=False):
                    _mostrar_aviso_form("form_ctb_nuevo_gasto")
                    _r_form_ctb_nuevo_gasto = _form_rev("form_ctb_nuevo_gasto")
                    with st.form(f"form_ctb_nuevo_gasto_{_r_form_ctb_nuevo_gasto}"):
                        gg1, gg2, gg3, gg4 = st.columns([0.95, 1.25, 1.2, 0.9])
                        g_fec = gg1.date_input("Fecha *", value=hoy_ctb)
                        g_cat = gg2.selectbox("Categoría *", CATEGORIAS_GASTO_CTB)
                        g_prov = gg3.text_input("Proveedor", placeholder="Ej. Estación Texaco / Operadora")
                        g_mon = gg4.number_input(f"Importe ({moneda_sim}) *", min_value=0.01, max_value=10000000.0, value=max(1.0, round(conv(50.0), 0)), step=10.0)

                        gg5, gg6, gg7 = st.columns([1.6, 1.0, 1.0])
                        g_conc = gg5.text_input("Concepto / Descripción *", placeholder="Ej. Combustible ronda supervisión semana 3")
                        g_met = gg6.selectbox("Método de pago", METODOS_PAGO_CTB)
                        g_est = gg7.selectbox("Estado", ["PAGADO", "POR_REVISAR", "POR_PAGAR"])

                        gg8, gg9, gg10 = st.columns(3)
                        opc_ctas_g = [None] + (ctas_raw_df["id"].tolist() if not ctas_raw_df.empty else [])
                        g_cta = gg8.selectbox("Cuenta / Caja afectada", opc_ctas_g, index=1 if len(opc_ctas_g) > 1 else 0, format_func=lambda cid: "— Sin cuenta (CxP)" if cid is None else ctas_raw_df.loc[ctas_raw_df["id"] == cid, "nombre"].values[0])
                        opc_pue_g = [None] + (puestos_df["id"].tolist() if not puestos_df.empty else [])
                        g_pue = gg9.selectbox("Asociar a puesto (costo directo)", opc_pue_g, format_func=lambda pid: "General (Empresa)" if pid is None else f"[{puestos_df.loc[puestos_df['id'] == pid, 'localidad'].values[0]}] {puestos_df.loc[puestos_df['id'] == pid, 'nombre'].values[0]}")
                        opc_cli_g = [None] + (empresas_df["id"].tolist() if not empresas_df.empty else [])
                        g_cli = gg10.selectbox("Asociar a cliente (opcional)", opc_cli_g, format_func=lambda cid: "Automático / General" if cid is None else empresas_df.loc[empresas_df["id"] == cid, "nombre"].values[0])

                        gg11, gg12 = st.columns([1.0, 2.0])
                        g_ref = gg11.text_input("N.º factura / comprobante", placeholder="Ej. B0100001234")
                        g_not = gg12.text_input("Notas adicionales", placeholder="Observaciones internas...")

                        if st.form_submit_button("💾 Guardar Gasto", type="primary", use_container_width=True):
                            ok_g, msg_g = crear_gasto_operativo(
                                fecha_obj=g_fec, categoria=g_cat, proveedor=g_prov, concepto=g_conc,
                                monto_eur=round(g_mon / moneda_tasa, 2), metodo_pago=g_met,
                                cuenta_bancaria_id=g_cta, puesto_id=g_pue, empresa_cliente_id=g_cli,
                                estado=g_est, referencia=g_ref, revisado=(g_est == "PAGADO"),
                                notas=g_not, actor=usuario_actual["username"],
                            )
                            if ok_g:
                                _reset_form_y_avisar("form_ctb_nuevo_gasto", msg_g)
                                st.rerun()
                            else:
                                st.error(msg_g)

            fg1, fg2, fg3 = st.columns([1.15, 1.1, 1.25])
            f_g_cat = fg1.selectbox("Categoría", ["Todas"] + CATEGORIAS_GASTO_CTB, key="ctb_fg_cat")
            f_g_est = fg2.selectbox("Estado", ["Todos", "PAGADO", "POR_REVISAR", "POR_PAGAR"], key="ctb_fg_est")
            f_g_per = fg3.selectbox("Período", ["Todo el historial", "Este mes", "Mes anterior", "Últimos 90 días"], key="ctb_fg_per")

            dg = gastos_df.copy()
            if not dg.empty:
                if f_g_cat != "Todas":
                    dg = dg[dg["categoria"] == f_g_cat]
                if f_g_est != "Todos":
                    dg = dg[dg["estado"] == f_g_est]
                if f_g_per != "Todo el historial":
                    d1_g, d2_g, _ = _rango_filtro_qb(f_g_per)
                    gdt = pd.to_datetime(dg["fecha"], errors="coerce").dt.date
                    dg = dg[(gdt >= d1_g) & (gdt <= d2_g)]

            tot_g_fil = float(dg["monto_eur"].sum()) if not dg.empty else 0.0
            n_g_rev = int((dg["revisado"] == 0).sum()) if not dg.empty else 0
            gm1, gm2, gm3 = st.columns(3)
            gm1.metric("Total Gastos (filtro)", _fmt_f(tot_g_fil))
            gm2.metric("Registros", len(dg))
            gm3.metric("Por Revisar", n_g_rev)

            if dg.empty:
                st.info("No hay gastos que coincidan con los filtros seleccionados.")
            else:
                vg = dg.copy()
                vg["Importe"] = vg["monto_eur"].apply(_fmt_f)
                vg["Rev."] = vg["revisado"].map({1: "✅", 0: "⏳"})
                vg["Conc."] = vg["conciliado"].map({1: "✅", 0: "⬜"})
                st.dataframe(
                    vg[["codigo", "fecha", "categoria", "proveedor", "concepto", "puesto_nombre", "cuenta_nombre", "Importe", "estado", "Rev.", "Conc."]].rename(
                        columns={
                            "codigo": "Código", "fecha": "Fecha", "categoria": "Categoría", "proveedor": "Proveedor",
                            "concepto": "Concepto", "puesto_nombre": "Puesto", "cuenta_nombre": "Cuenta", "estado": "Estado",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
                if puede_editar_ctb:
                    ga1, ga2, ga3 = st.columns([2.0, 1.0, 1.0], vertical_alignment="bottom")
                    g_sel_id = ga1.selectbox(
                        "Acción sobre gasto",
                        dg["id"].tolist(),
                        format_func=lambda gid: f"{dg.loc[dg['id'] == gid, 'codigo'].values[0]} — {dg.loc[dg['id'] == gid, 'concepto'].values[0][:40]}",
                        key="ctb_g_act_sel",
                    )
                    gr_sel = dg.loc[dg["id"] == g_sel_id].iloc[0]
                    if ga2.button("✅ Marcar Revisado" if int(gr_sel["revisado"]) == 0 else "⏳ Marcar Por Revisar", key="ctb_g_tog_rev", use_container_width=True):
                        marcar_conciliacion_mov("GASTO", int(g_sel_id), bool(int(gr_sel["conciliado"])), int(gr_sel["revisado"]) == 0)
                        st.rerun()
                    if ga3.button("🗑️ Eliminar gasto", key="ctb_g_del_btn", use_container_width=True):
                        eliminar_gasto_operativo(int(g_sel_id))
                        st.success("Gasto eliminado.")
                        st.rerun()

        with tg_2:
            kcp1, kcp2, kcp3 = st.columns(3)
            cxp_pend_eur = float(cxp_df[cxp_df["estado"] != "PAGADA"]["saldo_pendiente_eur"].sum()) if not cxp_df.empty else 0.0
            cxp_venc_eur = float(cxp_df[cxp_df["estado"] == "VENCIDA"]["saldo_pendiente_eur"].sum()) if not cxp_df.empty else 0.0
            kcp1.metric("CxP Proveedores Pendiente", _fmt_f(cxp_pend_eur))
            kcp2.metric("CxP Vencida", _fmt_f(cxp_venc_eur), f"{n_cxp_venc} factura(s)")
            kcp3.metric("Obligaciones Fiscales / TSS Pend.", _fmt_f(cl_pend_eur), f"{cl_pend_cnt} pendiente(s)")

            if puede_editar_ctb:
                with st.expander("➕ Registrar nueva factura / obligación de proveedor (CxP)", expanded=False):
                    _mostrar_aviso_form("form_ctb_nueva_cxp")
                    _r_form_ctb_nueva_cxp = _form_rev("form_ctb_nueva_cxp")
                    with st.form(f"form_ctb_nueva_cxp_{_r_form_ctb_nueva_cxp}"):
                        cx1, cx2, cx3 = st.columns([1.3, 1.1, 1.0])
                        cx_prov = cx1.text_input("Proveedor *")
                        cx_cat = cx2.selectbox("Categoría *", CATEGORIAS_GASTO_CTB)
                        cx_mon = cx3.number_input(f"Total ({moneda_sim}) *", min_value=0.01, max_value=10000000.0, value=max(1.0, round(conv(120.0), 0)), step=10.0)
                        cx4, cx5, cx6, cx7 = st.columns([1.6, 0.9, 0.9, 1.0])
                        cx_conc = cx4.text_input("Concepto *")
                        cx_fe = cx5.date_input("Emisión", value=hoy_ctb)
                        cx_fv = cx6.date_input("Vencimiento", value=hoy_ctb + timedelta(days=30))
                        cx_ref = cx7.text_input("N.º Factura Prov.")
                        opc_pue_cx = [None] + (puestos_df["id"].tolist() if not puestos_df.empty else [])
                        cx_pue = st.selectbox("Puesto asociado (opcional)", opc_pue_cx, format_func=lambda pid: "General (Empresa)" if pid is None else puestos_df.loc[puestos_df["id"] == pid, "nombre"].values[0])
                        if st.form_submit_button("💾 Registrar Cuenta por Pagar", type="primary", use_container_width=True):
                            ok_cx, msg_cx = crear_cuenta_por_pagar(
                                proveedor=cx_prov, categoria=cx_cat, concepto=cx_conc,
                                fecha_emision=cx_fe, fecha_vencimiento=cx_fv,
                                monto_total_eur=round(cx_mon / moneda_tasa, 2),
                                puesto_id=cx_pue, referencia=cx_ref, notas="", actor=usuario_actual["username"],
                            )
                            if ok_cx:
                                _reset_form_y_avisar("form_ctb_nueva_cxp", msg_cx)
                                st.rerun()
                            else:
                                st.error(msg_cx)

            if cxp_df.empty:
                st.info("No hay cuentas por pagar registradas.")
            else:
                vcx = cxp_df.copy()
                vcx["Total"] = vcx["monto_total_eur"].apply(_fmt_f)
                vcx["Pagado"] = vcx["monto_pagado_eur"].apply(_fmt_f)
                vcx["Saldo"] = vcx["saldo_pendiente_eur"].apply(_fmt_f)
                vcx["Estado"] = vcx["estado"].map({"VENCIDA": "🔴 Vencida", "PENDIENTE": "🟡 Pendiente", "PARCIAL": "🟦 Parcial", "PAGADA": "✅ Pagada"}).fillna(vcx["estado"])
                st.dataframe(
                    vcx[["codigo", "proveedor", "categoria", "concepto", "fecha_vencimiento", "Total", "Pagado", "Saldo", "Estado"]].rename(
                        columns={"codigo": "Código", "proveedor": "Proveedor", "categoria": "Categoría", "concepto": "Concepto", "fecha_vencimiento": "Vence"}
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

                cxp_ab = cxp_df[cxp_df["estado"] != "PAGADA"]
                if puede_editar_ctb and not cxp_ab.empty and not ctas_raw_df.empty:
                    st.markdown("**💳 Registrar Pago de Obligación (descuenta de Caja / Banco)**")
                    _mostrar_aviso_form("form_ctb_pagar_cxp")
                    _r_form_ctb_pagar_cxp = _form_rev("form_ctb_pagar_cxp")
                    with st.form(f"form_ctb_pagar_cxp_{_r_form_ctb_pagar_cxp}"):
                        pc1, pc2, pc3, pc4 = st.columns([1.6, 1.2, 0.9, 0.9])
                        cx_pay_id = pc1.selectbox(
                            "Obligación a pagar *",
                            cxp_ab["id"].tolist(),
                            format_func=lambda cid: f"{cxp_ab.loc[cxp_ab['id'] == cid, 'codigo'].values[0]} — {cxp_ab.loc[cxp_ab['id'] == cid, 'proveedor'].values[0]} (Saldo: {_fmt_f(float(cxp_ab.loc[cxp_ab['id'] == cid, 'saldo_pendiente_eur'].values[0]))})",
                        )
                        cx_cta_id = pc2.selectbox("Pagar desde", ctas_raw_df["id"].tolist(), format_func=lambda idc: ctas_raw_df.loc[ctas_raw_df["id"] == idc, "nombre"].values[0])
                        sal_def_m = conv(float(cxp_ab.loc[cxp_ab["id"] == cx_pay_id, "saldo_pendiente_eur"].values[0]))
                        cx_pay_mon = pc3.number_input(f"Importe ({moneda_sim})", min_value=0.01, max_value=10000000.0, value=max(0.01, float(sal_def_m)), step=10.0)
                        cx_pay_fec = pc4.date_input("Fecha pago", value=hoy_ctb)
                        cx_pay_ref = st.text_input("Referencia bancaria", placeholder="Ej. TRF-PROV-901")
                        if st.form_submit_button("✅ Aplicar Pago", type="primary", use_container_width=True):
                            ok_p, msg_p = registrar_pago_cxp(
                                cxp_id=int(cx_pay_id), cuenta_bancaria_id=int(cx_cta_id),
                                fecha_pago=cx_pay_fec, monto_eur=round(cx_pay_mon / moneda_tasa, 2),
                                referencia=cx_pay_ref, notas="", actor=usuario_actual["username"],
                            )
                            if ok_p:
                                _reset_form_y_avisar("form_ctb_pagar_cxp", msg_p)
                                st.rerun()
                            else:
                                st.error(msg_p)

        with tg_3:
            st.subheader("Presupuesto Mensual vs. Gastos Reales")
            pb1, pb2 = st.columns([1.0, 1.0])
            pres_mes = pb1.selectbox("Mes", list(range(1, 13)), index=hoy_ctb.month - 1, format_func=lambda m: MESES_LARGO_ES[m], key="ctb_pres_mes")
            pres_anio = pb2.number_input("Año", 2024, 2035, hoy_ctb.year, 1, key="ctb_pres_anio")
            per_p_k = f"{int(pres_anio):04d}-{int(pres_mes):02d}"

            pres_df_m = cargar_presupuestos_mensuales(per_p_k)
            pres_map = dict(zip(pres_df_m["categoria"], pres_df_m["monto_presupuestado_eur"])) if not pres_df_m.empty else {}

            # Gasto real por categoría en ese mes
            real_map = {}
            if not gastos_df.empty:
                gm_sub = gastos_df[gastos_df["fecha"].astype(str).str.startswith(per_p_k)]
                for cat_k, grp_v in gm_sub.groupby("categoria")["monto_eur"].sum().items():
                    real_map[str(cat_k)] = float(grp_v)
            # Nómina y aportes reales (cerrados o proyectados)
            nom_m_sub = nom_corr_df[nom_corr_df["periodo_clave"] == per_p_k] if (not nom_corr_df.empty and "periodo_clave" in nom_corr_df.columns) else pd.DataFrame()
            if not nom_m_sub.empty:
                real_map["Nómina y Aportes"] = float(nom_m_sub["total_coste_empresa"].sum())
            elif not cerrados.empty:
                cm_sub = cerrados[cerrados["entrada"].astype(str).str.startswith(per_p_k)]
                real_map["Nómina y Aportes"] = float(cm_sub["coste_laboral"].sum()) * (1.0 + pct_pat_cfg / 100.0) if not cm_sub.empty else 0.0

            filas_pb = []
            for cat_p in CATEGORIAS_PRESUPUESTO_CTB:
                bp = float(pres_map.get(cat_p, 0.0))
                rl = float(real_map.get(cat_p, 0.0))
                if bp == 0.0 and rl == 0.0:
                    continue
                var = round(bp - rl, 2)
                pct_e = round((rl / bp) * 100.0, 1) if bp > 0 else (100.0 if rl > 0 else 0.0)
                filas_pb.append({
                    "Categoría": cat_p,
                    "Presupuesto_eur": bp,
                    "Real_eur": rl,
                    "Variación_eur": var,
                    "% Ejec.": pct_e,
                    "Estado": "🔴 Excedido" if (bp > 0 and rl > bp) else ("🟡 Alerta (>85%)" if pct_e >= 85 else "🟢 En meta"),
                })

            if not filas_pb:
                st.info("No hay presupuesto ni gastos registrados para este mes.")
            else:
                df_pb = pd.DataFrame(filas_pb)
                tot_bp_e = float(df_pb["Presupuesto_eur"].sum())
                tot_rl_e = float(df_pb["Real_eur"].sum())
                pk1, pk2, pk3 = st.columns(3)
                pk1.metric("Presupuesto Total", _fmt_f(tot_bp_e))
                pk2.metric("Gasto Real Total", _fmt_f(tot_rl_e))
                pk3.metric("Disponible / Desvío", _fmt_f(tot_bp_e - tot_rl_e))

                fig_pb = go.Figure()
                fig_pb.add_trace(go.Bar(name="Presupuesto", x=df_pb["Categoría"], y=[conv(v) for v in df_pb["Presupuesto_eur"]], marker_color="#94a3b8"))
                fig_pb.add_trace(go.Bar(name="Gasto Real", x=df_pb["Categoría"], y=[conv(v) for v in df_pb["Real_eur"]], marker_color=["#ef4444" if (b > 0 and r > b) else "#0284c7" for b, r in zip(df_pb["Presupuesto_eur"], df_pb["Real_eur"])]))
                fig_pb.update_layout(barmode="group", height=290, plot_bgcolor="#ffffff", paper_bgcolor="#ffffff", margin=dict(l=40, r=20, t=20, b=60), yaxis=dict(gridcolor="#e2e8f0"))
                st.plotly_chart(fig_pb, use_container_width=True, config={"displayModeBar": False})

                v_pb = df_pb.copy()
                v_pb["Presupuesto"] = v_pb["Presupuesto_eur"].apply(_fmt_f)
                v_pb["Gasto Real"] = v_pb["Real_eur"].apply(_fmt_f)
                v_pb["Diferencia"] = v_pb["Variación_eur"].apply(_fmt_f)
                v_pb["% Ejec."] = v_pb["% Ejec."].apply(lambda x: f"{x:.1f}%")
                st.dataframe(v_pb[["Categoría", "Presupuesto", "Gasto Real", "Diferencia", "% Ejec.", "Estado"]], use_container_width=True, hide_index=True)

            if puede_editar_ctb:
                with st.expander("⚙️ Definir o ajustar presupuesto mensual por categoría", expanded=False):
                    with st.form("form_ctb_set_pres"):
                        sp_c1, sp_c2 = st.columns([1.4, 1.0])
                        cat_ed_p = sp_c1.selectbox("Categoría", CATEGORIAS_PRESUPUESTO_CTB)
                        val_def_p = conv(float(pres_map.get(cat_ed_p, 200.0)))
                        mon_ed_p = sp_c2.number_input(f"Presupuesto mensual ({moneda_sim})", min_value=0.0, max_value=50000000.0, value=float(val_def_p), step=50.0)
                        if st.form_submit_button("💾 Guardar Presupuesto", type="primary", use_container_width=True):
                            guardar_presupuesto_categoria(per_p_k, cat_ed_p, round(mon_ed_p / moneda_tasa, 2))
                            st.success(f"Presupuesto de '{cat_ed_p}' guardado para {per_p_k}.")
                            st.rerun()

    # ==========================================================================
    # SUBVISTA 4: CAJA, BANCOS Y CONCILIACIÓN BANCARIA
    # ==========================================================================
    elif fin_subvista == "bancos":
        tb_1, tb_2 = st.tabs(["🏦 Cuentas, Caja Chica y Movimientos", "🔗 Conciliación Bancaria"])

        with tb_1:
            if not ctas_res_df.empty:
                st.dataframe(
                    pd.DataFrame([{
                        "Cuenta": r["nombre"],
                        "Tipo": r["tipo"],
                        "Entidad": r["entidad"],
                        "N.º / Ref": r["numero_enmascarado"],
                        "Saldo Inicial": _fmt_f(float(r["saldo_inicial_eur"])),
                        "Saldo en Libros": _fmt_f(float(r["saldo_libros_eur"])),
                        "Saldo Extracto Banco": _fmt_f(float(r["saldo_banco_externo_eur"])),
                        "Diferencia": _fmt_f(float(r["diferencia_eur"])),
                        "Por Conciliar": int(r["por_conciliar"]),
                    } for _, r in ctas_res_df.iterrows()]),
                    use_container_width=True,
                    hide_index=True,
                )

            if puede_editar_ctb:
                c_b_izq, c_b_der = st.columns(2, gap="medium")
                with c_b_izq:
                    with st.expander("➕ Agregar nueva cuenta bancaria / caja / tarjeta", expanded=False):
                        _mostrar_aviso_form("form_ctb_new_cta")
                        _r_form_ctb_new_cta = _form_rev("form_ctb_new_cta")
                        with st.form(f"form_ctb_new_cta_{_r_form_ctb_new_cta}"):
                            nc_nom = st.text_input("Nombre de la cuenta *", placeholder="Ej. Banco BHD Dólares")
                            nc_t1, nc_t2 = st.columns(2)
                            nc_tip = nc_t1.selectbox("Tipo", ["BANCO", "CAJA", "TARJETA"])
                            nc_ent = nc_t2.text_input("Banco / Ubicación")
                            nc_n1, nc_n2, nc_n3 = st.columns(3)
                            nc_num = nc_n1.text_input("N.º enmascarado", placeholder="•••• 1234")
                            nc_si = nc_n2.number_input(f"Saldo inicial ({moneda_sim})", value=0.0, step=100.0)
                            nc_se = nc_n3.number_input(f"Saldo extracto ({moneda_sim})", value=0.0, step=100.0)
                            if st.form_submit_button("💾 Crear Cuenta", type="primary", use_container_width=True):
                                ok_nc, msg_nc = guardar_cuenta_bancaria(
                                    None, nc_nom, nc_tip, nc_ent, nc_num, moneda_cod,
                                    round(nc_si / moneda_tasa, 2), round(nc_se / moneda_tasa, 2),
                                )
                                if ok_nc:
                                    _reset_form_y_avisar("form_ctb_new_cta", msg_nc)
                                    st.rerun()
                                else:
                                    st.error(msg_nc)

                with c_b_der:
                    with st.expander("➕ Registrar movimiento bancario o transferencia", expanded=False):
                        modo_mv = st.radio("Operación", ["Movimiento / Comisión / Nómina", "Transferencia interna"], horizontal=True, key="ctb_mv_modo")
                        if modo_mv == "Movimiento / Comisión / Nómina":
                            _mostrar_aviso_form("form_ctb_new_mov")
                            _r_form_ctb_new_mov = _form_rev("form_ctb_new_mov")
                            with st.form(f"form_ctb_new_mov_{_r_form_ctb_new_mov}"):
                                mv1, mv2 = st.columns(2)
                                mv_cta = mv1.selectbox("Cuenta *", ctas_raw_df["id"].tolist(), format_func=lambda cid: ctas_raw_df.loc[ctas_raw_df["id"] == cid, "nombre"].values[0])
                                mv_tip = mv2.selectbox("Tipo *", list(TIPOS_MOV_BANCO_LABELS.keys()), format_func=lambda k: TIPOS_MOV_BANCO_LABELS[k])
                                mv3, mv4, mv5 = st.columns(3)
                                mv_fec = mv3.date_input("Fecha", value=hoy_ctb)
                                mv_mon = mv4.number_input(f"Importe ({moneda_sim}) *", min_value=0.01, max_value=50000000.0, value=max(1.0, round(conv(50.0), 0)), step=10.0)
                                mv_ref = mv5.text_input("Referencia")
                                mv_con = st.text_input("Concepto *", placeholder="Ej. Pago nómina mensual / Comisión transferencia")
                                if st.form_submit_button("💾 Registrar Movimiento", type="primary", use_container_width=True):
                                    ok_mv, msg_mv = crear_movimiento_bancario(
                                        int(mv_cta), mv_fec, mv_tip, mv_con, mv_ref,
                                        round(mv_mon / moneda_tasa, 2), True, usuario_actual["username"],
                                    )
                                    if ok_mv:
                                        _reset_form_y_avisar("form_ctb_new_mov", msg_mv)
                                        st.rerun()
                                    else:
                                        st.error(msg_mv)
                        else:
                            _mostrar_aviso_form("form_ctb_transf")
                            _r_form_ctb_transf = _form_rev("form_ctb_transf")
                            with st.form(f"form_ctb_transf_{_r_form_ctb_transf}"):
                                tr1, tr2 = st.columns(2)
                                tr_ori = tr1.selectbox("Cuenta Origen", ctas_raw_df["id"].tolist(), format_func=lambda cid: ctas_raw_df.loc[ctas_raw_df["id"] == cid, "nombre"].values[0])
                                tr_des = tr2.selectbox("Cuenta Destino", ctas_raw_df["id"].tolist(), index=min(1, len(ctas_raw_df) - 1), format_func=lambda cid: ctas_raw_df.loc[ctas_raw_df["id"] == cid, "nombre"].values[0])
                                tr3, tr4 = st.columns(2)
                                tr_mon = tr3.number_input(f"Monto ({moneda_sim}) *", min_value=0.01, max_value=50000000.0, value=max(1.0, round(conv(100.0), 0)), step=20.0)
                                tr_fec = tr4.date_input("Fecha", value=hoy_ctb)
                                tr_con = st.text_input("Concepto", value="Reposición de caja chica / transferencia interna")
                                if st.form_submit_button("🔁 Ejecutar Transferencia", type="primary", use_container_width=True):
                                    ok_tr, msg_tr = registrar_transferencia_bancaria(
                                        int(tr_ori), int(tr_des), tr_fec, round(tr_mon / moneda_tasa, 2),
                                        "", tr_con, usuario_actual["username"],
                                    )
                                    if ok_tr:
                                        _reset_form_y_avisar("form_ctb_transf", msg_tr)
                                        st.rerun()
                                    else:
                                        st.error(msg_tr)

        with tb_2:
            st.subheader("Conciliación Bancaria (Banco vs. Registros del Sistema)")
            if ctas_res_df.empty:
                st.info("Crea primero una cuenta bancaria o caja.")
            else:
                cb_sel_id = st.selectbox(
                    "Selecciona la cuenta a conciliar",
                    ctas_res_df["id"].tolist(),
                    format_func=lambda cid: f"{ctas_res_df.loc[ctas_res_df['id'] == cid, 'nombre'].values[0]} ({int(ctas_res_df.loc[ctas_res_df['id'] == cid, 'por_conciliar'].values[0])} por revisar)",
                    key="ctb_conc_cta_sel",
                )
                cta_c_row = ctas_res_df.loc[ctas_res_df["id"] == cb_sel_id].iloc[0]

                ck1, ck2, ck3, ck4 = st.columns(4)
                ck1.metric("Saldo según Banco", _fmt_f(float(cta_c_row["saldo_banco_externo_eur"])))
                ck2.metric("Saldo en Libros (Sistema)", _fmt_f(float(cta_c_row["saldo_libros_eur"])))
                dif_c_val = float(cta_c_row["diferencia_eur"])
                ck3.metric("Diferencia (Banco - Libros)", _fmt_f(dif_c_val), "Cuadrada" if abs(dif_c_val) < 0.05 else "Revisar", delta_color="normal" if abs(dif_c_val) < 0.05 else "inverse")
                ck4.metric("Movimientos sin conciliar", int(cta_c_row["por_conciliar"]))

                if puede_editar_ctb:
                    uc1, uc2 = st.columns([1.4, 0.8], vertical_alignment="bottom")
                    nuevo_ext_m = uc1.number_input(
                        f"Actualizar saldo real del extracto bancario ({moneda_sim})",
                        value=float(conv(float(cta_c_row["saldo_banco_externo_eur"]))),
                        step=10.0,
                        key=f"ctb_upd_ext_{cb_sel_id}",
                    )
                    if uc2.button("💾 Actualizar Saldo Banco", key=f"ctb_btn_ext_{cb_sel_id}", use_container_width=True):
                        actualizar_saldo_banco_externo(int(cb_sel_id), round(nuevo_ext_m / moneda_tasa, 2))
                        st.success("Saldo del extracto bancario actualizado.")
                        st.rerun()

                # Subida opcional de extracto CSV para cotejo rápido
                csv_ext = st.file_uploader("📄 Subir extracto bancario CSV (opcional — columnas: fecha, concepto, monto)", type=["csv"], key="ctb_csv_ext")
                if csv_ext is not None:
                    try:
                        df_ext_csv = pd.read_csv(csv_ext)
                        st.caption(f"Extracto cargado ({len(df_ext_csv)} líneas). Coteja los montos contra el libro abajo:")
                        st.dataframe(df_ext_csv.head(15), use_container_width=True, hide_index=True)
                    except Exception as ex_c:
                        st.warning(f"No se pudo leer el CSV: {ex_c}")

                sub_mu = mov_uni_df[mov_uni_df["cuenta_id"] == int(cb_sel_id)].copy() if not mov_uni_df.empty else pd.DataFrame()
                if sub_mu.empty:
                    st.info("No hay movimientos registrados en esta cuenta todavía.")
                else:
                    fil_c_est = st.radio("Mostrar movimientos", ["Todos", "Solo por conciliar", "Solo conciliados"], horizontal=True, key="ctb_conc_fil")
                    if fil_c_est == "Solo por conciliar":
                        sub_mu = sub_mu[sub_mu["conciliado"] == 0]
                    elif fil_c_est == "Solo conciliados":
                        sub_mu = sub_mu[sub_mu["conciliado"] == 1]

                    for _, mr in sub_mu.head(30).iterrows():
                        es_c = int(mr["conciliado"]) == 1
                        with st.container(border=True):
                            mc1, mc2, mc3 = st.columns([2.4, 1.0, 1.0], vertical_alignment="center")
                            mc1.markdown(
                                f"{'✅' if es_c else '⏳'} **{mr['fecha']}** · `{mr['tipo']}` — {_html_ctb.escape(str(mr['concepto']))}"
                                + (f" · Ref: `{mr['referencia']}`" if str(mr.get("referencia") or "").strip() else "")
                            )
                            m_sig = float(mr["monto_signed_eur"])
                            col_m = "#15803d" if m_sig >= 0 else "#dc2626"
                            mc2.markdown(f"<div style='text-align:right; font-weight:800; color:{col_m};'>{_fmt_f(m_sig)}</div>", unsafe_allow_html=True)
                            if puede_editar_ctb:
                                if mc3.button("Desconciliar" if es_c else "✓ Conciliar", key=f"ctb_cm_{mr['fuente']}_{mr['reg_id']}", use_container_width=True, type="secondary" if es_c else "primary"):
                                    marcar_conciliacion_mov(str(mr["fuente"]), int(mr["reg_id"]), not es_c, True)
                                    st.rerun()

    # ==========================================================================
    # SUBVISTA 5: ACTIVOS FIJOS (Y SINCRONIZACIÓN CON CONTROL DE HERRAMIENTAS)
    # ==========================================================================
    elif fin_subvista == "activos":
        ta_1, ta_2 = st.tabs(["🏗️ Registro Contable y Depreciación", "🧰 Equipos Operativos (desde Herramientas)"])

        with ta_1:
            tot_cost_a = float(activos_df["costo_adquisicion_eur"].sum()) if not activos_df.empty else 0.0
            tot_dep_ac = float(activos_df["dep_acumulada_eur"].sum()) if not activos_df.empty else 0.0
            tot_val_lb = float(activos_df["valor_libros_eur"].sum()) if not activos_df.empty else 0.0
            tot_dep_ms = float(activos_df["dep_mensual_eur"].sum()) if not activos_df.empty else 0.0
            ak1, ak2, ak3, ak4 = st.columns(4)
            ak1.metric("Costo Adquisición", _fmt_f(tot_cost_a))
            ak2.metric("Depreciación Acumulada", _fmt_f(tot_dep_ac))
            ak3.metric("Valor Neto en Libros", _fmt_f(tot_val_lb))
            ak4.metric("Depreciación Mensual", _fmt_f(tot_dep_ms))

            if puede_editar_ctb:
                with st.expander("➕ Registrar nuevo activo fijo (mobiliario, vehículo, cómputo, CCTV)", expanded=False):
                    _mostrar_aviso_form("form_ctb_new_activo")
                    _r_form_ctb_new_activo = _form_rev("form_ctb_new_activo")
                    with st.form(f"form_ctb_new_activo_{_r_form_ctb_new_activo}"):
                        af1, af2, af3 = st.columns([0.9, 1.5, 1.1])
                        a_cod = af1.text_input("Código *", value=f"ACT-{len(activos_df) + 1:03d}")
                        a_nom = af2.text_input("Nombre del activo *", placeholder="Ej. DVR + 8 Cámaras IP")
                        a_cat = af3.selectbox("Categoría *", CATEGORIAS_ACTIVO_CTB)
                        af4, af5, af6, af7 = st.columns(4)
                        a_fec = af4.date_input("Fecha compra", value=hoy_ctb)
                        a_cos = af5.number_input(f"Costo ({moneda_sim}) *", min_value=1.0, max_value=50000000.0, value=max(10.0, round(conv(500.0), 0)), step=50.0)
                        a_res = af6.number_input(f"Valor residual ({moneda_sim})", min_value=0.0, max_value=50000000.0, value=0.0, step=10.0)
                        a_vid = af7.number_input("Vida útil (meses)", min_value=6, max_value=360, value=36, step=6)
                        opc_pue_a = [None] + (puestos_df["id"].tolist() if not puestos_df.empty else [])
                        a_pue = st.selectbox("Ubicación / Puesto", opc_pue_a, format_func=lambda pid: "Oficina / Central" if pid is None else puestos_df.loc[puestos_df["id"] == pid, "nombre"].values[0])
                        a_not = st.text_input("Serie / notas")
                        if st.form_submit_button("💾 Registrar Activo Fijo", type="primary", use_container_width=True):
                            ok_af, msg_af = guardar_activo_fijo(
                                a_cod, a_nom, a_cat, a_fec,
                                round(a_cos / moneda_tasa, 2), round(a_res / moneda_tasa, 2),
                                int(a_vid), a_pue, a_not, usuario_actual["username"],
                            )
                            if ok_af:
                                _reset_form_y_avisar("form_ctb_new_activo", msg_af)
                                st.rerun()
                            else:
                                st.error(msg_af)

            if activos_df.empty:
                st.info("No hay activos fijos contabilizados.")
            else:
                va = activos_df.copy()
                va["Costo"] = va["costo_adquisicion_eur"].apply(_fmt_f)
                va["Dep. Mensual"] = va["dep_mensual_eur"].apply(_fmt_f)
                va["Dep. Acum."] = va["dep_acumulada_eur"].apply(_fmt_f)
                va["Valor Libros"] = va["valor_libros_eur"].apply(_fmt_f)
                va["% Dep."] = va["pct_depreciado"].apply(lambda x: f"{x:.1f}%")
                st.dataframe(
                    va[["codigo", "nombre", "categoria", "ubicacion_nombre", "fecha_adquisicion", "vida_util_meses", "Costo", "Dep. Mensual", "Dep. Acum.", "Valor Libros", "% Dep.", "estado"]].rename(
                        columns={
                            "codigo": "Código", "nombre": "Activo", "categoria": "Categoría",
                            "ubicacion_nombre": "Ubicación", "fecha_adquisicion": "Compra",
                            "vida_util_meses": "Vida (m)", "estado": "Estado",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

        with ta_2:
            st.caption("Vista sincronizada directamente con **🧰 Control de Herramientas** (no se duplica inventario físico). Puedes navegar allá para asignar/devolver radios, bastones o teléfonos.")
            inv_sync_df, _ = cargar_inventario_y_asignaciones_herramientas()
            if inv_sync_df.empty:
                st.info("No hay equipos operativos en Control de Herramientas.")
            else:
                st.dataframe(
                    inv_sync_df[["codigo", "nombre", "categoria", "marca_modelo", "cantidad_total", "cantidad_asignada", "cantidad_disponible", "estado"]].rename(
                        columns={
                            "codigo": "Código", "nombre": "Equipo", "categoria": "Categoría", "marca_modelo": "Marca / Modelo",
                            "cantidad_total": "Total", "cantidad_asignada": "Asignadas", "cantidad_disponible": "Disponibles", "estado": "Estado",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
            if permisos.get("control_herramientas", False):
                if st.button("🧰 Ir a Control de Herramientas", key="ctb_go_herr"):
                    st.session_state["modulo_key"] = "control_herramientas"
                    st.rerun()

    # ==========================================================================
    # SUBVISTA 6: REPORTES FINANCIEROS Y COSTOS POR PUESTO / CLIENTE
    # ==========================================================================
    elif fin_subvista == "reportes":
        tr_pl, tr_bg, tr_fe, tr_gm, tr_cp = st.tabs([
            "📑 Estado de Resultados (P&L)",
            "⚖️ Balance General",
            "💧 Flujo de Efectivo",
            "📆 Gastos por Mes",
            "🛰️ Costo por Puesto y Cliente",
        ])

        with tr_pl:
            st.subheader("Estado de Resultados Real (P&L)")
            pl_per = st.selectbox("Período del Estado de Resultados", ["Todo el historial", "Este mes", "Mes anterior", "Últimos 90 días"], key="ctb_rep_pl_per")
            d1_pl, d2_pl, lbl_pl_r = _rango_filtro_qb(pl_per)

            ing_fac_pl = 0.0
            if not fac_ctb_df.empty:
                f_dp = pd.to_datetime(fac_ctb_df["fecha_emision"], errors="coerce").dt.date
                f_s = fac_ctb_df[(fac_ctb_df["estado"] != "BORRADOR") & (f_dp >= d1_pl) & (f_dp <= d2_pl)]
                ing_fac_pl = sum(_monto_a_eur_base(r["subtotal"], r["moneda_codigo"], r.get("tasa_aplicada", 1.0), moneda_cod, moneda_tasa, tasa_sec_a_prin, moneda_sec_cod, moneda_sec_activa) for _, r in f_s.iterrows())
            ing_ops_pl = 0.0
            nom_dir_pl = 0.0
            if not cerrados.empty:
                c_dp = pd.to_datetime(cerrados["entrada"], errors="coerce").dt.date
                c_s = cerrados[(c_dp >= d1_pl) & (c_dp <= d2_pl)]
                ing_ops_pl = float(c_s["ingreso_facturado"].sum()) if not c_s.empty else 0.0
                nom_dir_pl = float(c_s["coste_laboral"].sum()) if not c_s.empty else 0.0

            ing_tot_pl = ing_fac_pl if ing_fac_pl > 0 else ing_ops_pl
            ap_pat_pl = round(nom_dir_pl * (pct_pat_cfg / 100.0), 2)
            util_bruta = round(ing_tot_pl - nom_dir_pl - ap_pat_pl, 2)

            g_s_pl = pd.DataFrame()
            if not gastos_df.empty:
                g_dp = pd.to_datetime(gastos_df["fecha"], errors="coerce").dt.date
                g_s_pl = gastos_df[(g_dp >= d1_pl) & (g_dp <= d2_pl)]
            gast_tot_pl = float(g_s_pl["monto_eur"].sum()) if not g_s_pl.empty else 0.0
            dep_mes_pl = float(activos_df["dep_mensual_eur"].sum()) if not activos_df.empty else 0.0
            mult_m = 1.0 if pl_per in ("Este mes", "Mes anterior") else (3.0 if pl_per == "Últimos 90 días" else 4.0)
            dep_tot_pl = round(dep_mes_pl * mult_m, 2)
            util_neta_pl = round(util_bruta - gast_tot_pl - dep_tot_pl, 2)

            lineas_pl = [
                ("Ingresos por Servicios de Seguridad (Base sin IVA)", ing_tot_pl),
                ("(-) Salarios y Recargos de Personal (Nómina / Turnos)", -nom_dir_pl),
                (f"(-) Aportes Patronales / Seguridad Social ({pct_pat_cfg:.2f}%)", -ap_pat_pl),
                ("(=) Utilidad Bruta Operativa", util_bruta),
            ]
            if not g_s_pl.empty:
                for cat_n, val_c in g_s_pl.groupby("categoria")["monto_eur"].sum().sort_values(ascending=False).items():
                    lineas_pl.append((f"(-) Gasto · {cat_n}", -float(val_c)))
            else:
                lineas_pl.append(("(-) Gastos Operativos", -gast_tot_pl))
            lineas_pl.append((f"(-) Depreciación de Activos Fijos ({mult_m:.0f} mes/es)", -dep_tot_pl))
            lineas_pl.append(("(=) UTILIDAD NETA DEL PERÍODO", util_neta_pl))

            df_pl_out = pd.DataFrame([{"Concepto": k, "Importe": _fmt_f(v), "Valor_Num": conv(v)} for k, v in lineas_pl])
            st.dataframe(df_pl_out[["Concepto", "Importe"]], use_container_width=True, hide_index=True)
            kpis_pl_exp = [
                ("Ingresos Base", _fmt_f(ing_tot_pl)),
                ("Utilidad Bruta", _fmt_f(util_bruta)),
                ("Gastos + Deprec.", _fmt_f(gast_tot_pl + dep_tot_pl)),
                ("Utilidad Neta", _fmt_f(util_neta_pl)),
            ]
            pdf_pl_bytes = generar_reporte_pdf_bytes(
                titulo=f"Estado de Resultados (P&L) - {moneda_cod}",
                subtitulo=f"Período: {lbl_pl_r}",
                kpis=kpis_pl_exp,
                secciones=[{
                    "titulo": "Detalle del Estado de Resultados",
                    "headers": ["Concepto", f"Importe ({moneda_cod})"],
                    "rows": df_pl_out[["Concepto", "Importe"]].values.tolist(),
                    "col_weights": [3.2, 1.1],
                }],
                orientacion="PORTRAIT",
            )
            df_pl_xl = df_pl_out[["Concepto", "Valor_Num"]].rename(columns={"Valor_Num": f"Importe ({moneda_cod})"})
            xlsx_pl_bytes = generar_reporte_excel_bytes(
                titulo=f"Estado de Resultados (P&L) — {moneda_cod}",
                subtitulo=f"Período: {lbl_pl_r}",
                hojas=[{
                    "nombre": "Estado Resultados",
                    "titulo": f"Estado de Resultados ({lbl_pl_r})",
                    "kpis": kpis_pl_exp,
                    "df": df_pl_xl,
                }],
            )
            exp_pl1, exp_pl2, _ = st.columns([1.15, 1.15, 1.4])
            exp_pl1.download_button(
                "📄 Exportar Estado de Resultados (PDF)",
                data=pdf_pl_bytes,
                file_name=f"estado_resultados_{hoy_ctb.strftime('%Y%m')}.pdf",
                mime="application/pdf",
                key="ctb_dl_pl_pdf",
                type="primary",
                use_container_width=True,
            )
            exp_pl2.download_button(
                "📊 Exportar Estado de Resultados (Excel)",
                data=xlsx_pl_bytes,
                file_name=f"estado_resultados_{hoy_ctb.strftime('%Y%m')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="ctb_dl_pl_xlsx",
                use_container_width=True,
            )

        with tr_bg:
            st.subheader("Balance General (Activos = Pasivos + Patrimonio)")
            act_caja = float(ctas_res_df["saldo_libros_eur"].sum()) if not ctas_res_df.empty else 0.0
            act_cxc = 0.0
            if not fac_ctb_df.empty:
                for _, fr_b in fac_ctb_df[fac_ctb_df["estado"] != "BORRADOR"].iterrows():
                    act_cxc += _monto_a_eur_base(fr_b.get("saldo_pendiente", 0.0), fr_b["moneda_codigo"], fr_b.get("tasa_aplicada", 1.0), moneda_cod, moneda_tasa, tasa_sec_a_prin, moneda_sec_cod, moneda_sec_activa)
            act_fijos = float(activos_df["valor_libros_eur"].sum()) if not activos_df.empty else 0.0
            tot_activos = round(act_caja + act_cxc + act_fijos, 2)

            pas_cxp = float(cxp_df[cxp_df["estado"] != "PAGADA"]["saldo_pendiente_eur"].sum()) if not cxp_df.empty else 0.0
            pas_fisc = cl_pend_eur
            pas_prest = round(bruto_nomina * ((1.0 / 6.0) + (30.0 / 365.0)), 2)
            tot_pasivos = round(pas_cxp + pas_fisc + pas_prest, 2)
            patrimonio_neto = round(tot_activos - tot_pasivos, 2)

            bg1, bg2, bg3 = st.columns(3)
            bg1.metric("Total Activos", _fmt_f(tot_activos))
            bg2.metric("Total Pasivos", _fmt_f(tot_pasivos))
            bg3.metric("Patrimonio Neto", _fmt_f(patrimonio_neto))

            bc1, bc2 = st.columns(2)
            bc1.markdown("**ACTIVOS**")
            bc1.dataframe(pd.DataFrame([
                {"Cuenta": "Caja y Bancos (Disponibilidad)", "Importe": _fmt_f(act_caja)},
                {"Cuenta": "Cuentas por Cobrar Clientes (CxC)", "Importe": _fmt_f(act_cxc)},
                {"Cuenta": "Activos Fijos Netos (dep. acum. restada)", "Importe": _fmt_f(act_fijos)},
                {"Cuenta": "TOTAL ACTIVOS", "Importe": _fmt_f(tot_activos)},
            ]), use_container_width=True, hide_index=True)

            bc2.markdown("**PASIVOS Y PATRIMONIO**")
            bc2.dataframe(pd.DataFrame([
                {"Cuenta": "Cuentas por Pagar Proveedores (CxP)", "Importe": _fmt_f(pas_cxp)},
                {"Cuenta": "Obligaciones Fiscales / TSS Pendientes", "Importe": _fmt_f(pas_fisc)},
                {"Cuenta": "Provisión Prestaciones Laborales", "Importe": _fmt_f(pas_prest)},
                {"Cuenta": "TOTAL PASIVOS", "Importe": _fmt_f(tot_pasivos)},
                {"Cuenta": "Patrimonio (Capital + Resultados Acum.)", "Importe": _fmt_f(patrimonio_neto)},
                {"Cuenta": "TOTAL PASIVO + PATRIMONIO", "Importe": _fmt_f(tot_pasivos + patrimonio_neto)},
            ]), use_container_width=True, hide_index=True)

        with tr_fe:
            st.subheader("Flujo de Efectivo Mensual (Entradas vs. Salidas)")
            n_meses_fe = st.slider("Meses a visualizar", 3, 12, 6, key="ctb_fe_meses")
            df_fe = calcular_flujo_efectivo_mensual(mov_uni_df, nom_corr_df, fichajes_df, pct_pat_cfg, meses_atras=n_meses_fe)
            fig_fe = go.Figure()
            fig_fe.add_trace(go.Bar(name="Entradas (Cobros)", x=df_fe["periodo_clave"], y=[conv(v) for v in df_fe["entradas_eur"]], marker_color="#22c55e"))
            fig_fe.add_trace(go.Bar(name="Salidas (Gastos + Nómina)", x=df_fe["periodo_clave"], y=[conv(v) for v in df_fe["salidas_eur"]], marker_color="#15803d"))
            fig_fe.add_trace(go.Scatter(name="Flujo Neto", x=df_fe["periodo_clave"], y=[conv(v) for v in df_fe["flujo_neto_eur"]], mode="lines+markers", line=dict(color="#0284c7", width=2.5)))
            fig_fe.update_layout(barmode="group", height=320, plot_bgcolor="#ffffff", paper_bgcolor="#ffffff", yaxis=dict(gridcolor="#e2e8f0"))
            st.plotly_chart(fig_fe, use_container_width=True, config={"displayModeBar": False})
            v_fe = df_fe.copy()
            v_fe["Entradas"] = v_fe["entradas_eur"].apply(_fmt_f)
            v_fe["Salidas"] = v_fe["salidas_eur"].apply(_fmt_f)
            v_fe["Flujo Neto"] = v_fe["flujo_neto_eur"].apply(_fmt_f)
            st.dataframe(v_fe[["periodo_clave", "Entradas", "Salidas", "Flujo Neto"]].rename(columns={"periodo_clave": "Mes"}), use_container_width=True, hide_index=True)

        with tr_gm:
            st.subheader("Reporte de Gastos por Mes y Categoría")
            if gastos_df.empty:
                st.info("No hay gastos registrados.")
            else:
                g_m = gastos_df.copy()
                g_m["mes"] = g_m["fecha"].astype(str).str[:7]
                g_m["importe"] = g_m["monto_eur"].apply(conv)
                st.plotly_chart(px.bar(g_m.groupby(["mes", "categoria"], as_index=False)["importe"].sum(), x="mes", y="importe", color="categoria", barmode="stack", title=f"Gastos Mensuales por Categoría ({moneda_sim})"), use_container_width=True)
                piv_gm = g_m.pivot_table(index="categoria", columns="mes", values="monto_eur", aggfunc="sum", fill_value=0.0)
                piv_gm["Total"] = piv_gm.sum(axis=1)
                piv_fmt_gm = piv_gm.copy()
                for c_gm in piv_fmt_gm.columns:
                    piv_fmt_gm[c_gm] = piv_fmt_gm[c_gm].apply(_fmt_f)
                st.dataframe(piv_fmt_gm.reset_index().rename(columns={"categoria": "Categoría"}), use_container_width=True, hide_index=True)

        with tr_cp:
            st.subheader("🛰️ Costo de Mantener Cada Puesto de Seguridad y Beneficio por Cliente")
            cp_c1, cp_c2 = st.columns([1.1, 1.3], vertical_alignment="center")
            per_cp_opc = ["Todo el historial", mes_act_k, mes_prev_k]
            sel_per_cp = cp_c1.selectbox("Período de análisis", per_cp_opc, format_func=lambda v: "Todo el historial" if v == "Todo el historial" else f"Mes {v}", key="ctb_cp_per")
            prorr_on = cp_c2.checkbox("Prorratear gastos generales de oficina/seguros entre puestos activos", value=True, key="ctb_cp_prorr")

            df_p_cost, df_c_cost = calcular_costos_puestos_y_clientes(
                puestos_df, empresas_df, fichajes_df, gastos_df, fac_ctb_df,
                pct_pat_cfg, moneda_cod, moneda_tasa, tasa_sec_a_prin, moneda_sec_cod, moneda_sec_activa,
                prorratear_gastos_fijos=prorr_on,
                periodo_clave="" if sel_per_cp == "Todo el historial" else sel_per_cp,
            )

            st.markdown("**1. Costo y Rentabilidad Real por Puesto de Seguridad**")
            if df_p_cost.empty:
                st.info("No hay puestos registrados.")
            else:
                fig_pc = go.Figure()
                fig_pc.add_trace(go.Bar(name="Costo Total Puesto", x=df_p_cost["Puesto"], y=[conv(v) for v in df_p_cost["Costo_Total_eur"]], marker_color="#f59e0b"))
                fig_pc.add_trace(go.Bar(name="Ingreso Facturable", x=df_p_cost["Puesto"], y=[conv(v) for v in df_p_cost["Ingreso_eur"]], marker_color="#0284c7"))
                fig_pc.add_trace(go.Bar(name="Beneficio Neto", x=df_p_cost["Puesto"], y=[conv(v) for v in df_p_cost["Beneficio_eur"]], marker_color=["#ef4444" if v < 0 else "#16a34a" for v in df_p_cost["Beneficio_eur"]]))
                fig_pc.update_layout(barmode="group", height=300, plot_bgcolor="#ffffff", paper_bgcolor="#ffffff", yaxis=dict(gridcolor="#e2e8f0"))
                st.plotly_chart(fig_pc, use_container_width=True, config={"displayModeBar": False})

                vp_c = df_p_cost.copy()
                for c_eu, c_lbl in [("Salarios_eur", "Salarios"), ("Aporte_Pat_eur", "Aporte Patr."), ("Gastos_Directos_eur", "Gastos Dir."), ("Prorrateo_Fijo_eur", "Prorr. Fijos"), ("Costo_Total_eur", "Costo Total"), ("Ingreso_eur", "Ingreso"), ("Beneficio_eur", "Beneficio")]:
                    vp_c[c_lbl] = vp_c[c_eu].apply(_fmt_f)
                vp_c["Margen %"] = vp_c["Margen_pct"].apply(lambda x: f"{x:.1f}%")
                vp_c["Estado"] = vp_c["En_Perdida"].map({True: "🔴 Revisar", False: "🟢 Rentable"})
                st.dataframe(vp_c[["Puesto", "Localidad", "Cliente", "Horas Ord.", "Horas Extra", "Salarios", "Aporte Patr.", "Gastos Dir.", "Prorr. Fijos", "Costo Total", "Ingreso", "Beneficio", "Margen %", "Estado"]], use_container_width=True, hide_index=True)

            st.markdown("**2. Beneficio Consolidado por Cliente**")
            if not df_c_cost.empty:
                vc_c = df_c_cost.copy()
                for c_eu, c_lbl in [("Ingresos_Base_eur", "Ingresos Base"), ("Costo_Personal_eur", "Personal"), ("Gastos_Directos_eur", "Gastos Dir."), ("Costo_Total_eur", "Costo Total"), ("Beneficio_Neto_eur", "Beneficio Neto"), ("Por_Cobrar_eur", "Por Cobrar")]:
                    vc_c[c_lbl] = vc_c[c_eu].apply(_fmt_f)
                vc_c["Margen %"] = vc_c["Margen_pct"].apply(lambda x: f"{x:.1f}%")
                vc_c["Cobro %"] = vc_c["Eficiencia_Cobro_pct"].apply(lambda x: f"{x:.1f}%")
                st.dataframe(vc_c[["Cliente", "Servicios", "Horas", "Ingresos Base", "Personal", "Gastos Dir.", "Costo Total", "Beneficio Neto", "Margen %", "Cobro %", "Por Cobrar"]], use_container_width=True, hide_index=True)
                secciones_cp_pdf = []
                hojas_cp_xl = []
                if not df_p_cost.empty:
                    vp_pdf_cols = ["Puesto", "Localidad", "Cliente", "Horas Ord.", "Horas Extra", "Salarios", "Aporte Patr.", "Gastos Dir.", "Prorr. Fijos", "Costo Total", "Ingreso", "Beneficio", "Margen %", "Estado"]
                    secciones_cp_pdf.append({
                        "titulo": "1. Costo y Rentabilidad por Puesto de Seguridad",
                        "headers": vp_pdf_cols,
                        "rows": vp_c[vp_pdf_cols].values.tolist(),
                    })
                    df_p_xl = pd.DataFrame({
                        "Puesto": df_p_cost["Puesto"],
                        "Localidad": df_p_cost["Localidad"],
                        "Cliente": df_p_cost["Cliente"],
                        "Horas Ord.": df_p_cost["Horas Ord."],
                        "Horas Extra": df_p_cost["Horas Extra"],
                        f"Salarios ({moneda_cod})": df_p_cost["Salarios_eur"].apply(conv),
                        f"Aporte Patr. ({moneda_cod})": df_p_cost["Aporte_Pat_eur"].apply(conv),
                        f"Gastos Dir. ({moneda_cod})": df_p_cost["Gastos_Directos_eur"].apply(conv),
                        f"Prorr. Fijos ({moneda_cod})": df_p_cost["Prorrateo_Fijo_eur"].apply(conv),
                        f"Costo Total ({moneda_cod})": df_p_cost["Costo_Total_eur"].apply(conv),
                        f"Ingreso ({moneda_cod})": df_p_cost["Ingreso_eur"].apply(conv),
                        f"Beneficio ({moneda_cod})": df_p_cost["Beneficio_eur"].apply(conv),
                        "Margen %": df_p_cost["Margen_pct"],
                        "Estado": df_p_cost["En_Perdida"].map({True: "Revisar", False: "Rentable"}),
                    })
                    hojas_cp_xl.append({"nombre": "Costo por Puesto", "titulo": "Costo por Puesto de Seguridad", "df": df_p_xl})

                vc_pdf_cols = ["Cliente", "Servicios", "Horas", "Ingresos Base", "Personal", "Gastos Dir.", "Costo Total", "Beneficio Neto", "Margen %", "Cobro %", "Por Cobrar"]
                secciones_cp_pdf.append({
                    "titulo": "2. Beneficio Consolidado por Cliente",
                    "headers": vc_pdf_cols,
                    "rows": vc_c[vc_pdf_cols].values.tolist(),
                })
                df_c_xl = pd.DataFrame({
                    "Cliente": df_c_cost["Cliente"],
                    "Servicios": df_c_cost["Servicios"],
                    "Horas": df_c_cost["Horas"],
                    f"Ingresos Base ({moneda_cod})": df_c_cost["Ingresos_Base_eur"].apply(conv),
                    f"Personal ({moneda_cod})": df_c_cost["Costo_Personal_eur"].apply(conv),
                    f"Gastos Dir. ({moneda_cod})": df_c_cost["Gastos_Directos_eur"].apply(conv),
                    f"Costo Total ({moneda_cod})": df_c_cost["Costo_Total_eur"].apply(conv),
                    f"Beneficio Neto ({moneda_cod})": df_c_cost["Beneficio_Neto_eur"].apply(conv),
                    "Margen %": df_c_cost["Margen_pct"],
                    "Cobro %": df_c_cost["Eficiencia_Cobro_pct"],
                    f"Por Cobrar ({moneda_cod})": df_c_cost["Por_Cobrar_eur"].apply(conv),
                })
                hojas_cp_xl.append({"nombre": "Beneficio por Cliente", "titulo": "Beneficio Consolidado por Cliente", "df": df_c_xl})

                per_lbl_cp = "Todo el historial" if sel_per_cp == "Todo el historial" else f"Mes {sel_per_cp}"
                pdf_cp_bytes = generar_reporte_pdf_bytes(
                    titulo=f"Costo por Puesto y Beneficio por Cliente ({moneda_cod})",
                    subtitulo=f"Período: {per_lbl_cp} · Prorrateo fijos: {'Sí' if prorr_on else 'No'}",
                    secciones=secciones_cp_pdf,
                    orientacion="LANDSCAPE",
                )
                xlsx_cp_bytes = generar_reporte_excel_bytes(
                    titulo=f"Costo por Puesto y Beneficio por Cliente ({moneda_cod})",
                    subtitulo=f"Período: {per_lbl_cp} · Prorrateo fijos: {'Sí' if prorr_on else 'No'}",
                    hojas=hojas_cp_xl,
                )
                exp_cp1, exp_cp2, _ = st.columns([1.2, 1.2, 1.3])
                exp_cp1.download_button(
                    "📄 Exportar Costos (PDF)",
                    data=pdf_cp_bytes,
                    file_name=f"costos_puestos_clientes_{hoy_ctb.strftime('%Y%m')}.pdf",
                    mime="application/pdf",
                    key="ctb_dl_cp_pdf",
                    type="primary",
                    use_container_width=True,
                )
                exp_cp2.download_button(
                    "📊 Exportar Costos (Excel)",
                    data=xlsx_cp_bytes,
                    file_name=f"costos_puestos_clientes_{hoy_ctb.strftime('%Y%m')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="ctb_dl_cp_xlsx",
                    use_container_width=True,
                )

    # ==========================================================================
    # SUBVISTA 7: IMPUESTOS Y PRESTACIONES LABORALES (CONSOLIDADOS)
    # ==========================================================================
    elif fin_subvista == "impuestos_prest":
        tp_imp, tp_pre = st.tabs(["🧾 Estimación Fiscal e Impuestos", "🛡️ Prestaciones Laborales"])
        with tp_imp:
            st.subheader("Estimación Fiscal Operativa")
            c_i1, c_i2 = st.columns(2)
            iva_repercutido_pct = c_i1.slider("IVA / ITBIS Repercutido en Servicios (%)", 0.0, 21.0, 18.0 if moneda_cod == "DOP" else 21.0, 1.0)
            irpf_ret_pct = c_i2.slider("Retención ISR / IRPF Promedio Nóminas (%)", 0.0, 24.0, 12.0, 1.0)
            iva_cobrar = round(ingresos_brutos * (iva_repercutido_pct / 100.0), 2)
            irpf_retener = round(bruto_nomina * (irpf_ret_pct / 100.0), 2)
            m1, m2, m3 = st.columns(3)
            if modo_vista_fin == "AMBAS" and moneda_sec_activa:
                m1.metric("Base Facturable", fmt_mon(ingresos_brutos), fmt_mon_sec(ingresos_brutos))
                m2.metric("IVA / ITBIS Repercutido", fmt_mon(iva_cobrar), fmt_mon_sec(iva_cobrar))
                m3.metric("Retención Nómina", fmt_mon(irpf_retener), fmt_mon_sec(irpf_retener))
            else:
                m1.metric("Base Facturable", _fmt_f(ingresos_brutos))
                m2.metric("IVA / ITBIS Repercutido", _fmt_f(iva_cobrar))
                m3.metric("Retención Nómina", _fmt_f(irpf_retener))


        with tp_pre:
            st.subheader("Provisión de Prestaciones y Devengos Laborales")
            if empleados_df.empty:
                st.info("No hay empleados registrados.")
            else:
                pre_rows = []
                for _, emp in empleados_df.iterrows():
                    base_emp = float(cerrados[cerrados["empleado_id"] == emp["id"]]["coste_laboral"].sum()) if not cerrados.empty else 0.0
                    paga_extra_prov = round(base_emp * (1.0 / 6.0), 2)
                    vacaciones_prov = round(base_emp * (30.0 / 365.0), 2)
                    pre_rows.append({
                        "Código": emp["codigo"],
                        "Vigilante": emp["nombre"],
                        "Devengo Base": _fmt_f(base_emp),
                        "Prov. Pagas Extra": _fmt_f(paga_extra_prov),
                        "Prov. Vacaciones": _fmt_f(vacaciones_prov),
                        "Total Prestaciones": _fmt_f(paga_extra_prov + vacaciones_prov),
                    })
                st.dataframe(pd.DataFrame(pre_rows), use_container_width=True, hide_index=True)



elif modulo_key == "clientes_facturacion":
    import calendar as _cal_cf_ui
    import html as _html_cf

    sincronizar_estados_facturas_vencidas()
    puede_editar_cf = usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO", "CONTABLE")

    # Recargar tablas frescas de CRM/Facturación
    conn_cf = get_connection()
    cli_df = pd.read_sql_query("SELECT * FROM empresas_cliente ORDER BY nombre ASC", conn_cf)
    fac_df = pd.read_sql_query(
        """
        SELECT fa.*, ec.nombre AS empresa_cliente, COALESCE(ec.rnc_cif, '') AS rnc_cif,
               COALESCE(ec.direccion_fiscal, '') AS direccion_fiscal,
               COALESCE(ec.telefono, '') AS telefono_cliente,
               COALESCE(ec.email_facturacion, '') AS email_facturacion,
               COALESCE(ec.contacto_facturacion, '') AS contacto_facturacion
        FROM facturas_emitidas fa
        JOIN empresas_cliente ec ON fa.empresa_cliente_id = ec.id
        ORDER BY fa.fecha_emision DESC, fa.id DESC
        """,
        conn_cf,
    )
    conn_cf.close()

    ct_df = cargar_contratos_clientes()
    pag_df = cargar_pagos_clientes()
    rec_df = cargar_reclamaciones_clientes()
    venc_df = obtener_facturas_vencidas_resumen()

    def _monto_a_principal(val: float, mon_origen: str, tasa_reg: float = 1.0) -> float:
        mc = str(mon_origen or "BASE_EUR").strip().upper()
        v = float(val or 0.0)
        if mc == "BASE_EUR" or mc not in MONEDAS_DISPONIBLES:
            return round(v * moneda_tasa, 2)
        if mc == moneda_cod:
            return round(v, 2)
        if moneda_sec_activa and mc == moneda_sec_cod:
            t_use = float(tasa_reg) if (tasa_reg and float(tasa_reg) > 0 and float(tasa_reg) != 1.0) else tasa_sec_a_prin
            return round(v * t_use, 2)
        t_orig_eur = float(MONEDAS_DISPONIBLES[mc]["tasa_defecto"])
        v_eur = v / t_orig_eur if t_orig_eur > 0 else v
        return round(v_eur * moneda_tasa, 2)

    def _fmt_prin(val_prin: float) -> str:
        return f"{moneda_sim} {float(val_prin or 0.0):,.2f}"

    def _valores_factura_cf(row_f):
        mc = str(row_f.get("moneda_codigo") or "BASE_EUR").strip().upper()
        if mc == "BASE_EUR" or mc not in MONEDAS_DISPONIBLES:
            tot_c = conv(float(row_f["total_factura"]))
            pag_c = conv(float(row_f.get("monto_pagado") or 0.0))
            sal_c = conv(float(row_f.get("saldo_pendiente") if pd.notna(row_f.get("saldo_pendiente")) else max(0.0, float(row_f["total_factura"]) - float(row_f.get("monto_pagado") or 0.0))))
            return moneda_cod, moneda_sim, conv(float(row_f["tarifa_hora"])), conv(float(row_f["subtotal"])), conv(float(row_f["iva_importe"])), tot_c, pag_c, sal_c, ""
        sim_f = MONEDAS_DISPONIBLES[mc]["simbolo"]
        tasa_f = float(row_f.get("tasa_aplicada") or 1.0)
        nota_t = f"1 {mc} = {tasa_f:,.4f} {moneda_cod}" if (mc != moneda_cod and tasa_f != 1.0) else ""
        tot_v = float(row_f["total_factura"])
        pag_v = float(row_f.get("monto_pagado") or 0.0)
        sal_v = float(row_f.get("saldo_pendiente") if pd.notna(row_f.get("saldo_pendiente")) else max(0.0, tot_v - pag_v))
        return mc, sim_f, float(row_f["tarifa_hora"]), float(row_f["subtotal"]), float(row_f["iva_importe"]), tot_v, pag_v, sal_v, nota_t

    hoy_cf = date.today()
    mes_act_iso = hoy_cf.strftime("%Y-%m")

    # Enriquecer fac_df con montos normalizados a moneda principal y días de vencimiento
    if not fac_df.empty:
        fac_df["total_prin"] = fac_df.apply(lambda r: _monto_a_principal(r["total_factura"], r["moneda_codigo"], r.get("tasa_aplicada", 1.0)), axis=1)
        fac_df["pagado_prin"] = fac_df.apply(lambda r: _monto_a_principal(r.get("monto_pagado", 0.0), r["moneda_codigo"], r.get("tasa_aplicada", 1.0)), axis=1)
        fac_df["saldo_prin"] = fac_df.apply(lambda r: _monto_a_principal(r.get("saldo_pendiente", 0.0), r["moneda_codigo"], r.get("tasa_aplicada", 1.0)), axis=1)
        def _dias_atraso(r):
            if str(r["estado"]).upper() in ("PAGADA", "BORRADOR") or float(r["saldo_prin"]) <= 0.01:
                return 0
            try:
                fv = date.fromisoformat(str(r["fecha_vencimiento"])[:10])
                return max(0, (hoy_cf - fv).days)
            except Exception:
                return 0
        fac_df["dias_atraso"] = fac_df.apply(_dias_atraso, axis=1)

    if not pag_df.empty:
        pag_df["monto_prin"] = pag_df.apply(lambda r: _monto_a_principal(r["monto_recibido"], r["moneda_codigo"], r.get("tasa_aplicada", 1.0)), axis=1)

    st.title(f"🧾 Gestión de Clientes y Facturación ({moneda_cod})")

    # Alerta destacada de facturas vencidas dentro del módulo
    if not venc_df.empty:
        items_m_fv = []
        for _, vr in venc_df.head(4).iterrows():
            sal_vp = _monto_a_principal(vr["saldo_pendiente"], vr["moneda_codigo"], vr.get("tasa_aplicada", 1.0))
            items_m_fv.append(
                f"<div class='crm-overdue-item'>• <b>{_html_cf.escape(str(vr['empresa_cliente']))}</b> — "
                f"Factura <b>{_html_cf.escape(str(vr['numero_factura']))}</b> · "
                f"Venció <b>{str(vr['fecha_vencimiento'])[:10]}</b> "
                f"(<b>{int(vr['dias_vencida'])} días de atraso</b>) · "
                f"Saldo vencido: <b>{_fmt_prin(sal_vp)}</b></div>"
            )
        st.markdown(
            '<div class="crm-overdue-banner">'
            f'<div class="crm-overdue-title">🚨 Alerta de Cartera Vencida — {len(venc_df)} factura(s) requieren gestión de cobro</div>'
            f'{"".join(items_m_fv)}'
            '</div>',
            unsafe_allow_html=True,
        )

    # Navegación de sub-módulos (espejo funcional de IDURAR + Rentabilidad)
    n_venc_b = len(venc_df)
    n_rec_ab = int(rec_df["estado"].isin(["ABIERTA", "EN_SEGUIMIENTO", "ESCALADA"]).sum()) if not rec_df.empty else 0
    cf_vistas = ["dashboard", "clientes", "facturas", "pagos", "reclamaciones", "rentabilidad"]
    cf_etq = {
        "dashboard": "📊 Dashboard",
        "clientes": "🏢 Clientes y Contratos",
        "facturas": f"📄 Facturas ({n_venc_b} venc.)" if n_venc_b > 0 else "📄 Facturas",
        "pagos": "💳 Pagos y Antigüedad",
        "reclamaciones": f"📣 Reclamaciones ({n_rec_ab})" if n_rec_ab > 0 else "📣 Reclamaciones",
        "rentabilidad": "📈 Rentabilidad",
    }
    if st.session_state.get("cf_subvista") not in cf_vistas:
        st.session_state["cf_subvista"] = "dashboard"

    cf_nav_cols = st.columns(len(cf_vistas), gap="small")
    for idx_cv, cv_k in enumerate(cf_vistas):
        if cf_nav_cols[idx_cv].button(
            cf_etq[cv_k],
            key=f"cf_nav_{cv_k}",
            type="primary" if st.session_state["cf_subvista"] == cv_k else "secondary",
            use_container_width=True,
        ):
            st.session_state["cf_subvista"] = cv_k
            st.rerun()

    cf_subvista = st.session_state["cf_subvista"]

    # ==========================================================================
    # SUBVISTA 1: DASHBOARD (ESTRUCTURA IDÉNTICA A IDURAR CRM/ERP)
    # ==========================================================================
    if cf_subvista == "dashboard":
        # Selector de período en cabecera discreta
        hd1, hd2, hd3 = st.columns([2.2, 1.1, 1.0], vertical_alignment="center")
        hd1.markdown(
            f"<div style='font-size:1.12rem; font-weight:800; color:#0f172a;'>Resumen Financiero B2B — {MESES_LARGO_ES[hoy_cf.month]} {hoy_cf.year}</div>"
            f"<div style='font-size:0.79rem; color:#64748b;'>Facturación, contratos, cobranza y cartera activa en <b>{moneda_cod}</b></div>",
            unsafe_allow_html=True,
        )
        alcance_dash_cf = hd2.selectbox(
            "Período KPI",
            ["Este mes", "Todo el historial"],
            key="cf_dash_scope",
            label_visibility="collapsed",
        )
        if hd3.button("⚡ Auto-Facturar Mes", key="cf_dash_go_auto", type="primary", use_container_width=True):
            st.session_state["cf_subvista"] = "facturas"
            st.rerun()

        # Cálculos para las 4 tarjetas superiores estilo IDURAR
        if alcance_dash_cf == "Este mes":
            fac_kpi = fac_df[fac_df["fecha_emision"].astype(str).str.startswith(mes_act_iso)] if not fac_df.empty else pd.DataFrame()
            pag_kpi = pag_df[pag_df["fecha_pago"].astype(str).str.startswith(mes_act_iso)] if not pag_df.empty else pd.DataFrame()
            lbl_per_k = "Este mes"
        else:
            fac_kpi = fac_df
            pag_kpi = pag_df
            lbl_per_k = "Acumulado"

        tot_facturado_k = float(fac_kpi["total_prin"].sum()) if not fac_kpi.empty else 0.0
        # Valor mensual de contratos vigentes / propuestos (equivalente a Quote en IDURAR)
        if not ct_df.empty:
            ct_val_df = ct_df[ct_df["estado"].isin(["ACEPTADO", "ENVIADO", "PENDIENTE"])].copy()
            tot_contratos_k = sum(
                (
                    conv(float(r["monto_mensual_fijo_eur"]))
                    if float(r.get("monto_mensual_fijo_eur") or 0.0) > 0
                    else conv(float(r["tarifa_acordada_eur"]) * float(r["horas_mensuales_base"] or 0.0))
                )
                for _, r in ct_val_df.iterrows()
            )
        else:
            tot_contratos_k = 0.0

        tot_pagos_k = float(pag_kpi["monto_prin"].sum()) if not pag_kpi.empty else 0.0
        # Saldo pendiente total (Due Balance / Not Paid) siempre refleja deuda viva real
        tot_saldo_pend_k = float(fac_df[fac_df["estado"] != "BORRADOR"]["saldo_prin"].sum()) if not fac_df.empty else 0.0

        # FILA 1: 4 TARJETAS KPI ESTILO IDURAR (Factura | Contratos | Pagos | Saldo Pendiente)
        c_k1, c_k2, c_k3, c_k4 = st.columns(4, gap="medium")
        def _crm_kpi(col_c, titulo_c, lbl_c, val_str, pill_cls):
            col_c.markdown(
                '<div class="crm-kpi-card">'
                f'<div class="crm-kpi-title">{titulo_c}</div>'
                f'<div class="crm-kpi-foot"><span class="crm-kpi-lbl">{lbl_c}</span>'
                f'<span class="crm-pill {pill_cls}">{val_str}</span></div>'
                '</div>',
                unsafe_allow_html=True,
            )

        _crm_kpi(c_k1, "Facturas", lbl_per_k, _fmt_prin(tot_facturado_k), "crm-pill-cyan")
        _crm_kpi(c_k2, "Contratos / Cotiz.", "Cartera mensual", _fmt_prin(tot_contratos_k), "crm-pill-purple")
        _crm_kpi(c_k3, "Pagos Recibidos", lbl_per_k, _fmt_prin(tot_pagos_k), "crm-pill-green")
        _crm_kpi(c_k4, "Saldo Pendiente", "Sin pagar", _fmt_prin(tot_saldo_pend_k), "crm-pill-red")

        # FILA 2: BLOQUE PRINCIPAL 2 COLUMNAS (IZQ: 3 COLUMNAS DE BARRAS | DER: RESUMEN DE CLIENTES)
        b_izq, b_der = st.columns([2.35, 1.0], gap="medium")

        def _render_bars_col(titulo_col, items_bars):
            rows_h = [f'<div class="crm-preview-title">{titulo_col}</div>']
            for lbl_b, pct_b, col_b, cnt_b in items_bars:
                w_css = max(0, min(100, int(round(pct_b))))
                rows_h.append(
                    '<div class="crm-bar-item">'
                    f'<div class="crm-bar-meta"><span>{lbl_b} <small style="color:#94a3b8;">({cnt_b})</small></span><span>{w_css} %</span></div>'
                    f'<div class="crm-bar-track"><div class="crm-bar-fill" style="width:{w_css}%; background:{col_b};"></div></div>'
                    '</div>'
                )
            return "".join(rows_h)

        with b_izq:
            with st.container(border=True):
                p1, p2, p3 = st.columns(3, gap="medium")

                # Col 1: Resumen de Facturas (Invoices Preview)
                n_fac_tot = len(fac_df)
                def _fac_stat(est_k):
                    c = int((fac_df["estado"] == est_k).sum()) if n_fac_tot > 0 else 0
                    return (c / n_fac_tot * 100.0) if n_fac_tot > 0 else 0.0, c

                inv_bars = [
                    ("Borrador", *_fac_stat("BORRADOR"), "#475569"),
                    ("Pendiente", *_fac_stat("PENDIENTE"), "#2563eb"),
                    ("Impaga", *_fac_stat("IMPAGA"), "#f59e0b"),
                    ("Vencida", *_fac_stat("VENCIDA"), "#ef4444"),
                    ("Parcial", *_fac_stat("PARCIAL"), "#06b6d4"),
                    ("Pagada", *_fac_stat("PAGADA"), "#84cc16"),
                ]
                p1.markdown(
                    _render_bars_col("Resumen de Facturas", [(a, b, d, c) for a, b, c, d in inv_bars]),
                    unsafe_allow_html=True,
                )

                # Col 2: Resumen de Contratos (Quotes Preview)
                n_ct_tot = len(ct_df)
                def _ct_stat(est_k):
                    c = int((ct_df["estado"] == est_k).sum()) if n_ct_tot > 0 else 0
                    return (c / n_ct_tot * 100.0) if n_ct_tot > 0 else 0.0, c

                ct_bars = [
                    ("Borrador", *_ct_stat("BORRADOR"), "#475569"),
                    ("Pendiente", *_ct_stat("PENDIENTE"), "#2563eb"),
                    ("Enviado", *_ct_stat("ENVIADO"), "#0ea5e9"),
                    ("Rechazado", *_ct_stat("RECHAZADO"), "#ef4444"),
                    ("Aceptado", *_ct_stat("ACEPTADO"), "#22c55e"),
                    ("Vencido", *_ct_stat("VENCIDO"), "#f59e0b"),
                ]
                p2.markdown(
                    _render_bars_col("Resumen de Contratos", [(a, b, d, c) for a, b, c, d in ct_bars]),
                    unsafe_allow_html=True,
                )

                # Col 3: Antigüedad de Saldos y Cobranza (Offers Preview)
                fac_pend_df = fac_df[(fac_df["estado"] != "BORRADOR") & (fac_df["saldo_prin"] > 0.01)] if not fac_df.empty else pd.DataFrame()
                tot_sal_base = float(fac_pend_df["saldo_prin"].sum()) if not fac_pend_df.empty else 0.0
                def _ag_stat(lo, hi=None):
                    if fac_pend_df.empty or tot_sal_base <= 0:
                        return 0.0, 0
                    if hi is None:
                        sub = fac_pend_df[fac_pend_df["dias_atraso"] >= lo]
                    else:
                        sub = fac_pend_df[(fac_pend_df["dias_atraso"] >= lo) & (fac_pend_df["dias_atraso"] <= hi)]
                    return (float(sub["saldo_prin"].sum()) / tot_sal_base * 100.0), len(sub)

                n_rec_tot = len(rec_df)
                pct_rec_ab = (n_rec_ab / n_rec_tot * 100.0) if n_rec_tot > 0 else 0.0

                ag_bars = [
                    ("Al día (0 d)", *_ag_stat(0, 0), "#22c55e"),
                    ("1–30 días", *_ag_stat(1, 30), "#3b82f6"),
                    ("31–60 días", *_ag_stat(31, 60), "#f59e0b"),
                    ("61–90 días", *_ag_stat(61, 90), "#f97316"),
                    ("+90 días", *_ag_stat(91, None), "#ef4444"),
                    ("Reclam. Abiertas", pct_rec_ab, n_rec_ab, "#8b5cf6"),
                ]
                p3.markdown(
                    _render_bars_col("Antigüedad y Cobranza", [(a, b, d, c) for a, b, c, d in ag_bars]),
                    unsafe_allow_html=True,
                )

        with b_der:
            with st.container(border=True):
                st.markdown("<div class='crm-preview-title' style='text-align:center; margin-bottom:0.2rem;'>Resumen de Clientes</div>", unsafe_allow_html=True)
                n_cli_tot = len(cli_df)
                n_cli_act = int((cli_df["estado"].fillna("ACTIVO") == "ACTIVO").sum()) if n_cli_tot > 0 else 0
                n_cli_nuevos = int(cli_df["fecha_alta"].fillna("").astype(str).str.startswith(mes_act_iso).sum()) if n_cli_tot > 0 else 0
                pct_nuevos = int(round((n_cli_nuevos / n_cli_tot) * 100)) if n_cli_tot > 0 else 0
                pct_activos = (n_cli_act / n_cli_tot * 100.0) if n_cli_tot > 0 else 0.0

                fig_cli_ring = go.Figure(
                    data=[
                        go.Pie(
                            values=[max(0, pct_nuevos), max(0, 100 - pct_nuevos)],
                            hole=0.78,
                            marker=dict(colors=["#1d4ed8", "#e2e8f0"]),
                            textinfo="none",
                            hoverinfo="skip",
                            sort=False,
                        )
                    ]
                )
                fig_cli_ring.update_layout(
                    showlegend=False,
                    margin=dict(l=8, r=8, t=8, b=8),
                    height=185,
                    paper_bgcolor="#ffffff",
                    annotations=[
                        dict(
                            text=f"<b>{pct_nuevos}%</b>",
                            x=0.5, y=0.5, font_size=24, showarrow=False, font=dict(color="#0f172a"),
                        )
                    ],
                )
                st.plotly_chart(fig_cli_ring, use_container_width=True, config={"displayModeBar": False})
                st.markdown(
                    f'<div class="crm-cust-sub">Clientes Nuevos Este Mes ({n_cli_nuevos})</div>'
                    '<div class="crm-cust-divider"></div>'
                    f'<div class="crm-cust-act-lbl">Clientes Activos ({n_cli_act} / {n_cli_tot})</div>'
                    f'<div class="crm-cust-act-val">↑ {pct_activos:.2f} %</div>',
                    unsafe_allow_html=True,
                )

        # FILA 3: FACTURAS RECIENTES Y ÚLTIMOS PAGOS RECIBIDOS (APILADAS A ANCHO COMPLETO)
        with st.container(border=True):
            st.markdown("<div class='crm-preview-title'>Facturas Recientes</div>", unsafe_allow_html=True)
            if fac_df.empty:
                st.info("No hay facturas emitidas aún.")
            else:
                vf_rec = fac_df.head(6).copy()
                vf_rec["Emisión"] = vf_rec["fecha_emision"].astype(str).str[:10]
                vf_rec["Vence"] = vf_rec["fecha_vencimiento"].fillna("").astype(str).str[:10]
                vf_rec["Atraso (d)"] = vf_rec["dias_atraso"].fillna(0).astype(int)
                vf_rec["Total"] = vf_rec["total_prin"].apply(_fmt_prin)
                vf_rec["Pagado"] = vf_rec["pagado_prin"].apply(_fmt_prin)
                vf_rec["Saldo"] = vf_rec["saldo_prin"].apply(_fmt_prin)
                vf_rec["Estado"] = vf_rec["estado"].map({
                    "PAGADA": "✅ Pagada", "PARCIAL": "🟦 Parcial", "VENCIDA": "🔴 Vencida",
                    "IMPAGA": "🟠 Impaga", "PENDIENTE": "🔵 Pendiente", "BORRADOR": "⚪ Borrador",
                }).fillna(vf_rec["estado"])
                st.dataframe(
                    vf_rec[["numero_factura", "empresa_cliente", "Emisión", "Vence", "Atraso (d)", "Total", "Pagado", "Saldo", "Estado"]].rename(
                        columns={"numero_factura": "N.º", "empresa_cliente": "Cliente"}
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

        with st.container(border=True):
            st.markdown("<div class='crm-preview-title'>Últimos Pagos Recibidos</div>", unsafe_allow_html=True)
            if pag_df.empty:
                st.info("No se han registrado pagos recibidos aún.")
            else:
                vp_rec = pag_df.head(6).copy()
                vp_rec["Fecha"] = vp_rec["fecha_pago"].astype(str).str[:10]
                vp_rec["Importe"] = vp_rec["monto_prin"].apply(_fmt_prin)
                vp_rec["Notas"] = vp_rec["notas"].fillna("").astype(str).replace("", "—")
                st.dataframe(
                    vp_rec[["referencia", "Fecha", "empresa_cliente", "numero_factura", "Importe", "metodo_pago", "Notas"]].rename(
                        columns={"referencia": "Referencia", "empresa_cliente": "Cliente", "numero_factura": "Factura", "metodo_pago": "Método"}
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

    # ==========================================================================
    # SUBVISTA 2: REGISTRO DE CLIENTES, DATOS FISCALES, CONTRATOS Y SERVICIOS
    # ==========================================================================
    elif cf_subvista == "clientes":
        tab_cli_reg, tab_cli_ct, tab_cli_srv = st.tabs([
            "🏢 Registro de Clientes y Datos Fiscales",
            "📑 Contratos de Servicios y Tarifas Acordadas",
            "🛰️ Servicios Contratados (desde Operaciones)",
        ])

        with tab_cli_reg:
            if not cli_df.empty:
                vc_t = cli_df.copy()
                vc_t["Tarifa Base"] = vc_t["tarifa_hora_facturada"].apply(lambda x: f"{fmt_mon(x)}/h")
                vc_t["Facturación"] = vc_t.apply(lambda r: f"Día {int(r.get('dia_facturacion') or 1)} · Créd. {int(r.get('dias_credito') or 30)} d", axis=1)
                vc_t["Estado"] = vc_t["estado"].fillna("ACTIVO").map({"ACTIVO": "🟢 Activo", "INACTIVO": "⚪ Inactivo"}).fillna("🟢 Activo")
                st.dataframe(
                    vc_t[["nombre", "razon_social", "rnc_cif", "contacto_facturacion", "telefono", "email_facturacion", "Tarifa Base", "Facturación", "Estado"]].rename(
                        columns={
                            "nombre": "Cliente", "razon_social": "Razón Social", "rnc_cif": "RNC / CIF",
                            "contacto_facturacion": "Contacto", "telefono": "Teléfono", "email_facturacion": "Email Facturación",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

            if puede_editar_cf:
                st.subheader("Alta o Edición de Cliente y Datos Fiscales")
                modo_cl = st.radio("Acción", ["✏️ Editar cliente existente", "➕ Registrar nuevo cliente"], horizontal=True, key="cf_cli_modo")
                cli_ed_id = None
                cli_ed_row = None
                if modo_cl == "✏️ Editar cliente existente" and not cli_df.empty:
                    cli_ed_id = st.selectbox(
                        "Seleccionar cliente",
                        cli_df["id"].tolist(),
                        format_func=lambda x: cli_df.loc[cli_df["id"] == x, "nombre"].values[0],
                        key="cf_cli_edit_sel",
                    )
                    cli_ed_row = cli_df.loc[cli_df["id"] == cli_ed_id].iloc[0]

                with st.container(border=True):
                    _mostrar_aviso_form("form_cf_cliente_fiscal")
                    _r_form_cf_cliente_fiscal = _form_rev("form_cf_cliente_fiscal")
                    with st.form(f"form_cf_cliente_fiscal_{_r_form_cf_cliente_fiscal}"):
                        fc1, fc2, fc3 = st.columns([1.2, 1.3, 1.0])
                        c_nom = fc1.text_input("Nombre comercial *", value=str(cli_ed_row["nombre"]) if cli_ed_row is not None else "")
                        c_raz = fc2.text_input("Razón social (fiscal)", value=str(cli_ed_row.get("razon_social") or "") if cli_ed_row is not None else "")
                        c_rnc = fc3.text_input("RNC / CIF / NIF *", value=str(cli_ed_row.get("rnc_cif") or "") if cli_ed_row is not None else "", placeholder="Ej. 1-31-84520-1 / B12345678")

                        fc4, fc5, fc6 = st.columns([1.5, 1.1, 0.9])
                        c_dir = fc4.text_input("Dirección fiscal", value=str(cli_ed_row.get("direccion_fiscal") or "") if cli_ed_row is not None else "")
                        c_ema = fc5.text_input("Email de facturación", value=str(cli_ed_row.get("email_facturacion") or "") if cli_ed_row is not None else "")
                        c_tel = fc6.text_input("Teléfono / WhatsApp", value=str(cli_ed_row.get("telefono") or "") if cli_ed_row is not None else "")

                        fc7, fc8, fc9, fc10 = st.columns([1.2, 0.9, 0.85, 0.85])
                        c_con = fc7.text_input("Contacto de cuentas por pagar", value=str(cli_ed_row.get("contacto_facturacion") or "") if cli_ed_row is not None else "")
                        tar_c_def = conv(float(cli_ed_row["tarifa_hora_facturada"])) if cli_ed_row is not None else max(1.0, conv(19.0))
                        c_tar = fc8.number_input(f"Tarifa base ({moneda_sim}/h)", min_value=0.5, max_value=100000.0, value=float(tar_c_def), step=0.5)
                        c_dia = fc9.number_input("Día facturación (1–28)", min_value=1, max_value=28, value=int(cli_ed_row.get("dia_facturacion") or 1) if cli_ed_row is not None else 1, step=1)
                        c_crd = fc10.number_input("Días de crédito", min_value=0, max_value=180, value=int(cli_ed_row.get("dias_credito") or 30) if cli_ed_row is not None else 30, step=5)

                        fc11, fc12, fc13 = st.columns([1.0, 0.8, 0.9])
                        mon_opts_c = list(MONEDAS_DISPONIBLES.keys())
                        cur_mp = str(cli_ed_row.get("moneda_preferida") or moneda_cod) if cli_ed_row is not None else moneda_cod
                        c_mp = fc11.selectbox("Moneda preferida", mon_opts_c, index=mon_opts_c.index(cur_mp) if cur_mp in mon_opts_c else 0)
                        c_iva = fc12.number_input("IVA / ITBIS (%)", min_value=0.0, max_value=30.0, value=float(cli_ed_row.get("iva_defecto") or (18.0 if moneda_cod == "DOP" else 21.0)) if cli_ed_row is not None else (18.0 if moneda_cod == "DOP" else 21.0), step=1.0)
                        cur_es_c = str(cli_ed_row.get("estado") or "ACTIVO") if cli_ed_row is not None else "ACTIVO"
                        c_est = fc13.selectbox("Estado", ["ACTIVO", "INACTIVO"], index=0 if cur_es_c == "ACTIVO" else 1)

                        c_not = st.text_input("Notas comerciales / condiciones de pago", value=str(cli_ed_row.get("notas") or "") if cli_ed_row is not None else "")
                        if st.form_submit_button("💾 Guardar Cliente y Datos Fiscales", type="primary", use_container_width=True):
                            ok_c, msg_c = guardar_cliente_crm(
                                cliente_id=cli_ed_id, nombre=c_nom, razon_social=c_raz, rnc_cif=c_rnc,
                                direccion_fiscal=c_dir, email_facturacion=c_ema, telefono=c_tel,
                                contacto_facturacion=c_con, tarifa_hora_eur=round(c_tar / moneda_tasa, 4),
                                dia_facturacion=int(c_dia), dias_credito=int(c_crd), moneda_preferida=c_mp,
                                iva_defecto=float(c_iva), estado=c_est, notas=c_not,
                            )
                            if ok_c:
                                _reset_form_y_avisar("form_cf_cliente_fiscal", msg_c)
                                st.rerun()
                            else:
                                st.error(msg_c)

        with tab_cli_ct:
            if ct_df.empty:
                st.info("No hay contratos de servicios registrados.")
            else:
                vct = ct_df.copy()
                vct["Tarifa Acordada"] = vct["tarifa_acordada_eur"].apply(lambda x: f"{fmt_mon(x)}/h")
                vct["Mensual Base"] = vct["monto_mensual_fijo_eur"].apply(fmt_mon)
                vct["Vigencia"] = vct["fecha_inicio"].astype(str) + " → " + vct["fecha_fin"].astype(str)
                vct["Modalidad"] = vct["modalidad_cobro"].map({
                    "HORAS_REALES": "Horas reales trabajadas",
                    "MENSUAL_FIJO": "Cuota mensual fija",
                    "HORAS_CONTRATADAS": "Horas contratadas fijas",
                }).fillna(vct["modalidad_cobro"])
                st.dataframe(
                    vct[["codigo", "empresa_cliente", "titulo", "Modalidad", "Tarifa Acordada", "horas_mensuales_base", "Mensual Base", "dia_facturacion", "Vigencia", "estado"]].rename(
                        columns={
                            "codigo": "Código", "empresa_cliente": "Cliente", "titulo": "Contrato",
                            "horas_mensuales_base": "H. Mes Base", "dia_facturacion": "Día Fact.", "estado": "Estado",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

            if puede_editar_cf and not cli_df.empty:
                st.subheader("Crear o Actualizar Contrato de Servicios")
                modo_ct = st.radio("Acción contrato", ["➕ Nuevo contrato", "✏️ Editar contrato existente"], horizontal=True, key="cf_ct_modo")
                ct_ed_id = None
                ct_ed_r = None
                if modo_ct == "✏️ Editar contrato existente" and not ct_df.empty:
                    ct_ed_id = st.selectbox(
                        "Seleccionar contrato",
                        ct_df["id"].tolist(),
                        format_func=lambda x: f"{ct_df.loc[ct_df['id'] == x, 'codigo'].values[0]} — {ct_df.loc[ct_df['id'] == x, 'empresa_cliente'].values[0]}",
                        key="cf_ct_ed_sel",
                    )
                    ct_ed_r = ct_df.loc[ct_df["id"] == ct_ed_id].iloc[0]

                with st.container(border=True):
                    _mostrar_aviso_form("form_cf_contrato")
                    _r_form_cf_contrato = _form_rev("form_cf_contrato")
                    with st.form(f"form_cf_contrato_{_r_form_cf_contrato}"):
                        ct1, ct2, ct3 = st.columns([0.9, 1.3, 1.5])
                        f_ct_cod = ct1.text_input("Código *", value=str(ct_ed_r["codigo"]) if ct_ed_r is not None else f"CTR-{hoy_cf.strftime('%Y')}-{len(ct_df)+1:03d}")
                        cli_ids_ct = cli_df["id"].tolist()
                        idx_c_ct = cli_ids_ct.index(int(ct_ed_r["empresa_cliente_id"])) if (ct_ed_r is not None and int(ct_ed_r["empresa_cliente_id"]) in cli_ids_ct) else 0
                        f_ct_cli = ct2.selectbox("Cliente *", cli_ids_ct, index=idx_c_ct, format_func=lambda x: cli_df.loc[cli_df["id"] == x, "nombre"].values[0])
                        f_ct_tit = ct3.text_input("Título del contrato *", value=str(ct_ed_r["titulo"]) if ct_ed_r is not None else "Servicio de Vigilancia Física 24/7")

                        mods_ct = ["HORAS_REALES", "MENSUAL_FIJO", "HORAS_CONTRATADAS"]
                        idx_m_ct = mods_ct.index(str(ct_ed_r["modalidad_cobro"])) if (ct_ed_r is not None and str(ct_ed_r["modalidad_cobro"]) in mods_ct) else 0
                        ct4, ct5, ct6, ct7 = st.columns([1.2, 0.9, 0.9, 1.0])
                        f_ct_mod = ct4.selectbox("Modalidad de cobro *", mods_ct, index=idx_m_ct, format_func=lambda m: {"HORAS_REALES": "Por horas reales trabajadas", "MENSUAL_FIJO": "Monto mensual fijo", "HORAS_CONTRATADAS": "Por horas contratadas fijas"}[m])
                        f_ct_tar = ct5.number_input(f"Tarifa ({moneda_sim}/h)", min_value=0.5, max_value=100000.0, value=float(conv(float(ct_ed_r["tarifa_acordada_eur"]))) if ct_ed_r is not None else max(1.0, float(conv(19.0))), step=0.5)
                        f_ct_hrs = ct6.number_input("Horas mes base", min_value=1.0, max_value=10000.0, value=float(ct_ed_r["horas_mensuales_base"]) if ct_ed_r is not None else 720.0, step=10.0)
                        f_ct_fij = ct7.number_input(f"Cuota fija ({moneda_sim}/mes)", min_value=0.0, max_value=10000000.0, value=float(conv(float(ct_ed_r["monto_mensual_fijo_eur"]))) if ct_ed_r is not None else 0.0, step=100.0)

                        ct8, ct9, ct10, ct11, ct12, ct13 = st.columns(6)
                        f_ct_dia = ct8.number_input("Día fact.", 1, 28, int(ct_ed_r["dia_facturacion"]) if ct_ed_r is not None else 1, 1)
                        f_ct_crd = ct9.number_input("Crédito (d)", 0, 180, int(ct_ed_r["dias_credito"]) if ct_ed_r is not None else 30, 5)
                        f_ct_iva = ct10.number_input("IVA/ITBIS %", 0.0, 30.0, float(ct_ed_r["iva_pct"]) if ct_ed_r is not None else (18.0 if moneda_cod == "DOP" else 21.0), 1.0)
                        try:
                            di_ct = date.fromisoformat(str(ct_ed_r["fecha_inicio"])[:10]) if ct_ed_r is not None else hoy_cf
                            df_ct = date.fromisoformat(str(ct_ed_r["fecha_fin"])[:10]) if ct_ed_r is not None else (hoy_cf + timedelta(days=365))
                        except Exception:
                            di_ct, df_ct = hoy_cf, hoy_cf + timedelta(days=365)
                        f_ct_ini = ct11.date_input("Inicio", value=di_ct)
                        f_ct_fin = ct12.date_input("Fin", value=df_ct)
                        idx_e_ct = ESTADOS_CONTRATO_CRM.index(str(ct_ed_r["estado"])) if (ct_ed_r is not None and str(ct_ed_r["estado"]) in ESTADOS_CONTRATO_CRM) else 4
                        f_ct_est = ct13.selectbox("Estado", ESTADOS_CONTRATO_CRM, index=idx_e_ct)

                        f_ct_not = st.text_input("Cláusulas / notas del contrato", value=str(ct_ed_r.get("notas") or "") if ct_ed_r is not None else "")
                        if st.form_submit_button("💾 Guardar Contrato de Servicios", type="primary", use_container_width=True):
                            ok_ct, msg_ct = guardar_contrato_cliente(
                                contrato_id=ct_ed_id, codigo=f_ct_cod, empresa_cliente_id=int(f_ct_cli),
                                titulo=f_ct_tit, modalidad_cobro=f_ct_mod,
                                tarifa_acordada_eur=round(f_ct_tar / moneda_tasa, 4),
                                horas_mensuales_base=float(f_ct_hrs),
                                monto_mensual_fijo_eur=round(f_ct_fij / moneda_tasa, 2),
                                dia_facturacion=int(f_ct_dia), dias_credito=int(f_ct_crd),
                                iva_pct=float(f_ct_iva), fecha_inicio=f_ct_ini, fecha_fin=f_ct_fin,
                                estado=f_ct_est, notas=f_ct_not, creado_por=usuario_actual["username"],
                            )
                            if ok_ct:
                                _reset_form_y_avisar("form_cf_contrato", msg_ct)
                                st.rerun()
                            else:
                                st.error(msg_ct)

        with tab_cli_srv:
            st.caption(
                "Vista sincronizada directamente con **🛰️ Control de Operaciones** (sin duplicar registros). "
                "Estos servicios contratados alimentan la facturación automática mensual."
            )
            if puestos_df.empty:
                st.info("No hay puestos/servicios registrados aún.")
            else:
                vsrv_c = puestos_df.copy()
                vsrv_c["Tarifa Cliente"] = vsrv_c["tarifa_hora_facturada"].apply(lambda x: f"{fmt_mon(x)}/h")
                st.dataframe(
                    vsrv_c[["empresa_nombre", "nombre", "localidad", "horario_contratado", "vigilantes_requeridos", "Tarifa Cliente", "fecha_inicio_servicio", "fecha_fin_servicio", "estado_servicio"]].rename(
                        columns={
                            "empresa_nombre": "Cliente", "nombre": "Puesto / Servicio", "localidad": "Localidad",
                            "horario_contratado": "Horario Contratado", "vigilantes_requeridos": "Vig./Turno",
                            "fecha_inicio_servicio": "Inicio", "fecha_fin_servicio": "Fin", "estado_servicio": "Estado",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
            b_cfs1, b_cfs2 = st.columns(2)
            if permisos.get("usuarios_permisos", False):
                if b_cfs1.button("📍 Crear / editar garitas y GPS en Administración", key="cf_go_adm_garitas", use_container_width=True):
                    st.session_state["modulo_key"] = "usuarios_permisos"
                    st.rerun()
            if permisos.get("control_operaciones", False):
                if b_cfs2.button("🛡️ Configurar cobertura y turnos en Control de Operaciones", key="cf_go_ops_srv", use_container_width=True):
                    st.session_state["modulo_key"] = "control_operaciones"
                    st.session_state["ops_subvista"] = "servicios"
                    st.rerun()

    # ==========================================================================
    # SUBVISTA 3: FACTURAS EMITIDAS, PDF Y AUTO-FACTURACIÓN MENSUAL
    # ==========================================================================
    elif cf_subvista == "facturas":
        tab_f_auto, tab_f_list, tab_f_man = st.tabs([
            "⚡ Facturación Mensual Automática",
            "📄 Facturas Emitidas, Pendientes y PDF",
            "➕ Emitir Factura Manual (2 Monedas)",
        ])

        with tab_f_auto:
            st.markdown(
                "**Generación automática de facturas mensuales** basada en contratos vigentes, "
                "servicios contratados y horas reales cerradas del mes."
            )
            af1, af2, af3 = st.columns([1.0, 1.0, 1.3])
            mes_auto = af1.selectbox("Mes a facturar", list(range(1, 13)), index=hoy_cf.month - 1, format_func=lambda m: MESES_LARGO_ES[m], key="cf_auto_mes")
            anio_auto = af2.number_input("Año", min_value=2024, max_value=2035, value=hoy_cf.year, step=1, key="cf_auto_anio")
            est_auto = af3.selectbox("Estado inicial al emitir", ["PENDIENTE", "IMPAGA", "BORRADOR"], index=0, key="cf_auto_est")

            prop_df = previsualizar_facturacion_mensual_auto(
                int(anio_auto), int(mes_auto), cli_df, puestos_df, ct_df, fichajes_df, fac_df, moneda_cod, moneda_tasa
            )
            if prop_df.empty:
                st.info("No hay clientes activos disponibles para facturación automática.")
            else:
                vp_auto = prop_df.copy()
                vp_auto["Tarifa"] = vp_auto["tarifa_mon"].apply(_fmt_prin)
                vp_auto["Subtotal"] = vp_auto["subtotal_mon"].apply(_fmt_prin)
                vp_auto["Impuesto"] = vp_auto["iva_mon"].apply(_fmt_prin)
                vp_auto["Total"] = vp_auto["total_mon"].apply(_fmt_prin)
                vp_auto["Estado Mes"] = vp_auto["ya_facturado"].map({True: "✅ Ya facturado", False: "🟡 Listo para emitir"})
                st.dataframe(
                    vp_auto[["cliente_nombre", "contrato_codigo", "puestos_activos", "base_calculo", "horas_facturar", "Tarifa", "Subtotal", "Impuesto", "Total", "fecha_vencimiento", "Estado Mes"]].rename(
                        columns={
                            "cliente_nombre": "Cliente", "contrato_codigo": "Contrato", "puestos_activos": "Puestos",
                            "base_calculo": "Base de Cálculo", "horas_facturar": "Horas", "fecha_vencimiento": "Vence",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

                pend_auto_df = prop_df[~prop_df["ya_facturado"]]
                if pend_auto_df.empty:
                    st.success(f"✅ Todos los clientes activos ya tienen su factura emitida para {MESES_LARGO_ES[int(mes_auto)]} {int(anio_auto)}.")
                elif puede_editar_cf:
                    sel_clis_auto = st.multiselect(
                        "Selecciona los clientes a facturar automáticamente",
                        pend_auto_df["cliente_id"].tolist(),
                        default=pend_auto_df["cliente_id"].tolist(),
                        format_func=lambda cid: (
                            f"{pend_auto_df.loc[pend_auto_df['cliente_id'] == cid, 'cliente_nombre'].values[0]} — "
                            f"{_fmt_prin(pend_auto_df.loc[pend_auto_df['cliente_id'] == cid, 'total_mon'].values[0])}"
                        ),
                        key="cf_auto_sel_clis",
                    )
                    if st.button(f"⚡ Generar {len(sel_clis_auto)} Factura(s) Mensual(es) Automáticamente", key="cf_btn_run_auto", type="primary", use_container_width=True, disabled=(len(sel_clis_auto) == 0)):
                        creadas_ok = 0
                        errores_au = []
                        for cid_g in sel_clis_auto:
                            rg = pend_auto_df.loc[pend_auto_df["cliente_id"] == cid_g].iloc[0]
                            num_auto = f"FAC-{rg['periodo_clave'].replace('-', '')}-C{int(cid_g):02d}-{datetime.now().strftime('%H%M')}"
                            ok_g, msg_g = emitir_factura_crm(
                                numero_factura=num_auto,
                                empresa_cliente_id=int(cid_g),
                                fecha_emision=rg["fecha_emision"],
                                fecha_vencimiento=rg["fecha_vencimiento"],
                                concepto=f"Servicios de seguridad contratados ({int(rg['puestos_activos'])} puesto/s) — {rg['periodo_lbl']}",
                                horas_facturadas=float(rg["horas_facturar"]),
                                tarifa_hora=float(rg["tarifa_mon"]),
                                iva_pct=float(rg["iva_pct"]),
                                moneda_codigo=moneda_cod,
                                tasa_aplicada=1.0,
                                estado_inicial=est_auto,
                                periodo_clave=str(rg["periodo_clave"]),
                                contrato_id=rg["contrato_id"] if pd.notna(rg["contrato_id"]) else None,
                                origen="AUTOMATICA",
                                notas=f"Generada automáticamente ({rg['base_calculo']})",
                                subtotal_override=float(rg["subtotal_mon"]),
                            )
                            if ok_g:
                                creadas_ok += 1
                            else:
                                errores_au.append(msg_g)
                        if creadas_ok > 0:
                            st.success(f"✅ Se generaron {creadas_ok} factura(s) mensual(es) automáticamente.")
                        for e_m in errores_au:
                            st.error(e_m)
                        st.rerun()

        with tab_f_list:
            if fac_df.empty:
                st.info("Aún no existen facturas emitidas.")
            else:
                ff1, ff2, ff3 = st.columns([1.2, 1.1, 1.3])
                fil_cli_f = ff1.selectbox("Cliente", ["Todos"] + sorted(fac_df["empresa_cliente"].dropna().unique().tolist()), key="cf_fil_f_cli")
                fil_est_f = ff2.selectbox("Estado", ["Todas", "Solo Pendientes / Vencidas"] + ESTADOS_FACTURA_CRM, key="cf_fil_f_est")
                fil_q_f = ff3.text_input("🔍 Buscar factura", placeholder="N.º factura, concepto o período...", key="cf_fil_f_q")

                df_fl = fac_df.copy()
                if fil_cli_f != "Todos":
                    df_fl = df_fl[df_fl["empresa_cliente"] == fil_cli_f]
                if fil_est_f == "Solo Pendientes / Vencidas":
                    df_fl = df_fl[df_fl["estado"].isin(["PENDIENTE", "IMPAGA", "VENCIDA", "PARCIAL"])]
                elif fil_est_f != "Todas":
                    df_fl = df_fl[df_fl["estado"] == fil_est_f]
                if fil_q_f.strip():
                    qf = fil_q_f.strip().lower()
                    df_fl = df_fl[
                        df_fl["numero_factura"].str.lower().str.contains(qf, na=False)
                        | df_fl["concepto"].str.lower().str.contains(qf, na=False)
                        | df_fl["periodo_clave"].fillna("").str.lower().str.contains(qf, na=False)
                    ]

                filas_fu = []
                for _, rfa in df_fl.iterrows():
                    mc, sim_f, _, sub_v, iva_v, tot_v, pag_v, sal_v, nota_t = _valores_factura_cf(rfa)
                    filas_fu.append({
                        "N.º Factura": rfa["numero_factura"],
                        "Cliente": rfa["empresa_cliente"],
                        "Emisión": str(rfa["fecha_emision"])[:10],
                        "Vence": str(rfa.get("fecha_vencimiento") or "")[:10],
                        "Atraso (d)": int(rfa["dias_atraso"]),
                        "Total": f"{tot_v:,.2f} {sim_f}",
                        "Pagado": f"{pag_v:,.2f} {sim_f}",
                        "Saldo": f"{sal_v:,.2f} {sim_f}",
                        "Origen": rfa.get("origen") or "MANUAL",
                        "Estado": rfa["estado"],
                    })
                st.dataframe(pd.DataFrame(filas_fu), use_container_width=True, hide_index=True)

                if not df_fl.empty:
                    st.markdown("**📄 Descargar PDF o Actualizar Estado de Factura**")
                    ac1, ac2, ac3 = st.columns([1.6, 1.0, 1.2], vertical_alignment="bottom")
                    fac_sel_num = ac1.selectbox("Factura", df_fl["numero_factura"].tolist(), key="cf_sel_dl_fac")
                    f_obj = df_fl.loc[df_fl["numero_factura"] == fac_sel_num].iloc[0]
                    mc_dl, _, tar_dl, sub_dl, iva_dl, tot_dl, pag_dl, sal_dl, nota_t_dl = _valores_factura_cf(f_obj)
                    pdf_bytes = generar_factura_pdf_bytes(
                        numero_factura=str(f_obj["numero_factura"]),
                        fecha_emision=str(f_obj["fecha_emision"])[:10],
                        emisor_nombre="SERVIP SECURITY",
                        cliente_nombre=str(f_obj["empresa_cliente"]),
                        concepto=str(f_obj["concepto"]),
                        horas=float(f_obj["horas_facturadas"]),
                        tarifa_hora=tar_dl,
                        subtotal=sub_dl,
                        iva_pct=float(f_obj["iva_pct"]),
                        iva_importe=iva_dl,
                        total=tot_dl,
                        moneda_codigo=mc_dl,
                        nota_tasa=nota_t_dl,
                        cliente_rnc=str(f_obj.get("rnc_cif") or ""),
                        cliente_direccion=str(f_obj.get("direccion_fiscal") or ""),
                        fecha_vencimiento=str(f_obj.get("fecha_vencimiento") or "")[:10],
                        monto_pagado=pag_dl,
                        saldo_pendiente=sal_dl,
                        estado_factura=str(f_obj["estado"]),
                    )
                    ac2.download_button(
                        label=f"⬇️ PDF ({mc_dl})",
                        data=pdf_bytes,
                        file_name=f"{fac_sel_num}_{mc_dl}.pdf",
                        mime="application/pdf",
                        type="primary",
                        use_container_width=True,
                    )
                    if puede_editar_cf:
                        cur_est_o = str(f_obj["estado"])
                        new_est_f = ac3.selectbox(
                            "Cambiar estado",
                            ESTADOS_FACTURA_CRM,
                            index=ESTADOS_FACTURA_CRM.index(cur_est_o) if cur_est_o in ESTADOS_FACTURA_CRM else 0,
                            key="cf_chg_est_sel",
                        )
                        if new_est_f != cur_est_o:
                            if st.button(f"💾 Confirmar estado → {new_est_f}", key="cf_chg_est_btn"):
                                ok_e, msg_e = actualizar_estado_factura_crm(int(f_obj["id"]), new_est_f)
                                if ok_e:
                                    st.success(msg_e)
                                    st.rerun()

        with tab_f_man:
            if not puede_editar_cf:
                st.info("Solo Administración y Contabilidad pueden emitir facturas.")
            elif cli_df.empty:
                st.warning("Primero registra un cliente.")
            else:
                with st.container(border=True):
                    fm_top1, fm_top2 = st.columns([1.4, 1.0])
                    f_cli_id = fm_top1.selectbox(
                        "Empresa Cliente *",
                        cli_df["id"].tolist(),
                        format_func=lambda x: cli_df.loc[cli_df["id"] == x, "nombre"].values[0],
                        key="cf_man_cli_sel",
                    )
                    cli_r_m = cli_df.loc[cli_df["id"] == f_cli_id].iloc[0]
                    opc_mon_f = [moneda_cod] + ([moneda_sec_cod] if moneda_sec_activa else [])
                    mon_f_sel = fm_top2.selectbox(
                        "Moneda de la factura",
                        opc_mon_f,
                        format_func=lambda c: MONEDAS_DISPONIBLES[c]["nombre"],
                        key="cf_man_mon_sel",
                    )
                    sim_f_sel = MONEDAS_DISPONIBLES[mon_f_sel]["simbolo"]

                    tasa_f_ap = 1.0
                    if mon_f_sel == moneda_sec_cod and moneda_sec_activa:
                        tasa_f_ap = st.number_input(
                            f"Tasa congelada (1 {moneda_sec_cod} = ? {moneda_cod})",
                            min_value=0.0001, max_value=100000.0, value=float(tasa_sec_a_prin),
                            step=0.01 if tasa_sec_a_prin < 10 else 0.5, key="cf_man_tasa",
                        )
                        tar_h_m = round(conv(float(cli_r_m["tarifa_hora_facturada"])) / tasa_f_ap, 2)
                    else:
                        tar_h_m = conv(float(cli_r_m["tarifa_hora_facturada"]))

                    cerr_cf = fichajes_df[fichajes_df["estado"] == "CERRADO"] if not fichajes_df.empty else pd.DataFrame()
                    hrs_sug = float(cerr_cf[cerr_cf["empresa_cliente"] == cli_r_m["nombre"]][["horas_ordinarias", "horas_extra"]].sum().sum()) if not cerr_cf.empty else 160.0

                    m1, m2, m3, m4 = st.columns([1.2, 0.9, 0.9, 0.9])
                    num_fm = m1.text_input("N.º Factura *", value=f"FAC-{datetime.now().strftime('%Y%m%d-%H%M')}", key="cf_man_num")
                    f_em_m = m2.date_input("Fecha emisión", value=hoy_cf, key="cf_man_fem")
                    f_ven_m = m3.date_input("Fecha vencimiento", value=hoy_cf + timedelta(days=int(cli_r_m.get("dias_credito") or 30)), key="cf_man_fven")
                    est_fm = m4.selectbox("Estado inicial", ["PENDIENTE", "IMPAGA", "BORRADOR"], key="cf_man_est")

                    m5, m6, m7 = st.columns(3)
                    hrs_fm = m5.number_input("Horas a facturar", 0.5, 10000.0, max(1.0, round(hrs_sug, 2)), 1.0, key="cf_man_hrs")
                    tar_fm = m6.number_input(f"Tarifa ({sim_f_sel}/h)", 0.01, 1000000.0, max(0.01, float(tar_h_m)), 1.0, key=f"cf_man_tar_{f_cli_id}_{mon_f_sel}")
                    iva_fm = m7.number_input("IVA / ITBIS (%)", 0.0, 30.0, float(cli_r_m.get("iva_defecto") or (18.0 if mon_f_sel == "DOP" else 21.0)), 1.0, key=f"cf_man_iva_{f_cli_id}_{mon_f_sel}")

                    conc_fm = st.text_input("Concepto *", value="Servicios de vigilancia física, control de garitas y seguridad", key="cf_man_conc")
                    sub_pm = round(hrs_fm * tar_fm, 2)
                    iva_pm = round(sub_pm * (iva_fm / 100.0), 2)
                    tot_pm = round(sub_pm + iva_pm, 2)
                    st.caption(f"Vista previa: Subtotal **{sub_pm:,.2f} {sim_f_sel}** · Impuesto **{iva_pm:,.2f} {sim_f_sel}** · **Total: {tot_pm:,.2f} {sim_f_sel}**")

                    if st.button("🧾 Emitir y Guardar Factura", key="cf_btn_emit_man", type="primary", use_container_width=True):
                        ok_fm, msg_fm = emitir_factura_crm(
                            numero_factura=num_fm, empresa_cliente_id=int(f_cli_id),
                            fecha_emision=f_em_m, fecha_vencimiento=f_ven_m,
                            concepto=conc_fm, horas_facturadas=hrs_fm, tarifa_hora=tar_fm,
                            iva_pct=iva_fm, moneda_codigo=mon_f_sel, tasa_aplicada=tasa_f_ap,
                            estado_inicial=est_fm, periodo_clave=f_em_m.strftime("%Y-%m"), origen="MANUAL",
                        )
                        if ok_fm:
                            st.success(msg_fm)
                            st.rerun()
                        else:
                            st.error(msg_fm)

    # ==========================================================================
    # SUBVISTA 4: PAGOS RECIBIDOS Y ANTIGÜEDAD DE SALDOS (AGING REPORT)
    # ==========================================================================
    elif cf_subvista == "pagos":
        tab_p_reg, tab_p_age = st.tabs(["💳 Registrar y Consultar Pagos Recibidos", "⏳ Antigüedad de Saldos por Cliente"])

        with tab_p_reg:
            fac_cobrables = fac_df[(fac_df["estado"] != "BORRADOR") & (fac_df["saldo_prin"] > 0.01)] if not fac_df.empty else pd.DataFrame()
            if puede_editar_cf:
                st.subheader("Registrar Pago Recibido de Cliente")
                if fac_cobrables.empty:
                    st.success("✅ No hay facturas con saldo pendiente por cobrar.")
                else:
                    with st.container(border=True):
                        pg1, pg2 = st.columns([1.8, 1.0])
                        fac_pg_id = pg1.selectbox(
                            "Factura a abonar / liquidar *",
                            fac_cobrables["id"].tolist(),
                            format_func=lambda fid: (
                                f"{fac_cobrables.loc[fac_cobrables['id'] == fid, 'numero_factura'].values[0]} — "
                                f"{fac_cobrables.loc[fac_cobrables['id'] == fid, 'empresa_cliente'].values[0]} "
                                f"[{fac_cobrables.loc[fac_cobrables['id'] == fid, 'estado'].values[0]}]"
                            ),
                            key="cf_pg_fac_sel",
                        )
                        fr_pg = fac_cobrables.loc[fac_cobrables["id"] == fac_pg_id].iloc[0]
                        mc_pg, sim_pg, _, _, _, tot_pg, pag_pg, sal_pg, _ = _valores_factura_cf(fr_pg)
                        pg2.metric("Saldo Pendiente Factura", f"{sal_pg:,.2f} {sim_pg}")

                        _mostrar_aviso_form("form_cf_pago_recibido")
                        _r_form_cf_pago_recibido = _form_rev("form_cf_pago_recibido")
                        with st.form(f"form_cf_pago_recibido_{_r_form_cf_pago_recibido}"):
                            pp1, pp2, pp3, pp4 = st.columns(4)
                            f_pg_fec = pp1.date_input("Fecha de pago *", value=hoy_cf)
                            f_pg_mon = pp2.number_input(f"Monto recibido ({sim_pg}) *", min_value=0.01, max_value=max(0.01, float(sal_pg)), value=float(sal_pg), step=10.0)
                            f_pg_met = pp3.selectbox("Método de pago *", METODOS_PAGO_CRM)
                            f_pg_ref = pp4.text_input("Referencia / N.º comprobante", placeholder="Ej. TRF-88412")
                            f_pg_not = st.text_input("Notas del cobro (opcional)", placeholder="Ej. Pago total recibido en cuenta corriente...")
                            if st.form_submit_button("💰 Registrar Pago y Actualizar Saldo", type="primary", use_container_width=True):
                                ok_pg, msg_pg = registrar_pago_factura_crm(
                                    factura_id=int(fac_pg_id), fecha_pago=f_pg_fec,
                                    monto_recibido=float(f_pg_mon), metodo_pago=f_pg_met,
                                    referencia=f_pg_ref, notas=f_pg_not, registrado_por=usuario_actual["username"],
                                )
                                if ok_pg:
                                    _reset_form_y_avisar("form_cf_pago_recibido", msg_pg)
                                    st.rerun()
                                else:
                                    st.error(msg_pg)

            st.subheader("Historial de Pagos Recibidos")
            if pag_df.empty:
                st.info("No hay pagos registrados todavía.")
            else:
                vph = pag_df.copy()
                vph["Importe"] = vph["monto_prin"].apply(_fmt_prin)
                st.dataframe(
                    vph[["referencia", "fecha_pago", "empresa_cliente", "numero_factura", "Importe", "metodo_pago", "notas", "registrado_por"]].rename(
                        columns={
                            "referencia": "Referencia", "fecha_pago": "Fecha", "empresa_cliente": "Cliente",
                            "numero_factura": "Factura", "metodo_pago": "Método", "notas": "Notas", "registrado_por": "Registrado Por",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

        with tab_p_age:
            st.subheader("Antigüedad de Saldos (Cartera por Cobrar)")
            fac_ab_age = fac_df[(fac_df["estado"] != "BORRADOR") & (fac_df["saldo_prin"] > 0.01)] if not fac_df.empty else pd.DataFrame()
            if fac_ab_age.empty:
                st.success("✅ Cartera limpia: saldo pendiente actual igual a 0.")
            else:
                def _bucket_tramo(d):
                    if d <= 0:
                        return "Al día (Por vencer)"
                    if d <= 30:
                        return "1–30 días"
                    if d <= 60:
                        return "31–60 días"
                    if d <= 90:
                        return "61–90 días"
                    return "+90 días"

                fac_ab_age = fac_ab_age.copy()
                fac_ab_age["tramo"] = fac_ab_age["dias_atraso"].apply(_bucket_tramo)
                orden_tramos = ["Al día (Por vencer)", "1–30 días", "31–60 días", "61–90 días", "+90 días"]
                piv_age = fac_ab_age.pivot_table(index="empresa_cliente", columns="tramo", values="saldo_prin", aggfunc="sum", fill_value=0.0)
                for tr_c in orden_tramos:
                    if tr_c not in piv_age.columns:
                        piv_age[tr_c] = 0.0
                piv_age = piv_age[orden_tramos]
                piv_age["Total Pendiente"] = piv_age.sum(axis=1)

                # KPI por tramo
                ak_cols = st.columns(5)
                for idx_t, tr_c in enumerate(orden_tramos):
                    ak_cols[idx_t].metric(tr_c, _fmt_prin(float(piv_age[tr_c].sum())))

                # Gráfico de barras de antigüedad
                tot_tramos = [float(piv_age[tr_c].sum()) for tr_c in orden_tramos]
                fig_age = go.Figure(
                    data=[
                        go.Bar(
                            x=orden_tramos,
                            y=tot_tramos,
                            width=0.48,
                            text=[f"<b>{_fmt_prin(v)}</b>" for v in tot_tramos],
                            textposition="outside",
                            marker=dict(color=["#22c55e", "#3b82f6", "#f59e0b", "#f97316", "#ef4444"]),
                        )
                    ]
                )
                fig_age.update_layout(
                    height=270,
                    margin=dict(l=45, r=20, t=24, b=35),
                    plot_bgcolor="#ffffff",
                    paper_bgcolor="#ffffff",
                    yaxis=dict(title=f"Saldo ({moneda_sim})", gridcolor="#e2e8f0", range=[0, max(1.0, max(tot_tramos) * 1.28)]),
                )
                try:
                    fig_age.update_layout(barcornerradius=10)
                except Exception:
                    pass
                st.plotly_chart(fig_age, use_container_width=True, config={"displayModeBar": False})

                piv_fmt = piv_age.reset_index().rename(columns={"empresa_cliente": "Cliente"})
                for col_m in orden_tramos + ["Total Pendiente"]:
                    piv_fmt[col_m] = piv_fmt[col_m].apply(_fmt_prin)
                st.dataframe(piv_fmt, use_container_width=True, hide_index=True)

    # ==========================================================================
    # SUBVISTA 5: HISTORIAL DE RECLAMACIONES Y GESTIÓN DE COBRANZA
    # ==========================================================================
    elif cf_subvista == "reclamaciones":
        if puede_editar_cf and not cli_df.empty:
            st.subheader("Registrar Reclamación o Gestión de Cobranza")
            with st.container(border=True):
                _mostrar_aviso_form("form_cf_reclamacion")
                _r_form_cf_reclamacion = _form_rev("form_cf_reclamacion")
                with st.form(f"form_cf_reclamacion_{_r_form_cf_reclamacion}"):
                    r1, r2, r3, r4 = st.columns([1.3, 1.3, 1.0, 0.9])
                    rc_cli = r1.selectbox("Cliente *", cli_df["id"].tolist(), format_func=lambda x: cli_df.loc[cli_df["id"] == x, "nombre"].values[0])
                    opc_fac_rc = [None] + (fac_df["id"].tolist() if not fac_df.empty else [])
                    rc_fac = r2.selectbox(
                        "Factura asociada (opcional)",
                        opc_fac_rc,
                        format_func=lambda fid: "General (sin factura)" if fid is None else (
                            f"{fac_df.loc[fac_df['id'] == fid, 'numero_factura'].values[0]} "
                            f"({fac_df.loc[fac_df['id'] == fid, 'empresa_cliente'].values[0]})"
                        ),
                    )
                    rc_tipo = r3.selectbox("Tipo *", ["Reclamación de Pago", "Recordatorio Preventivo", "Disputa de Factura", "Reclamación de Servicio"])
                    rc_can = r4.selectbox("Canal *", ["WhatsApp", "Correo Electrónico", "Llamada Telefónica", "Carta Formal", "Reunión"])
                    rc_desc = st.text_area("Detalle de la reclamación / gestión *", height=85, placeholder="Ej. Se contactó a contabilidad del cliente por factura vencida...")
                    rc_prox = st.text_input("Próxima acción acordada", placeholder="Ej. Seguimiento el viernes / promesa de pago...")
                    if st.form_submit_button("📣 Registrar en Historial de Reclamaciones", type="primary", use_container_width=True):
                        ok_r, msg_r = crear_reclamacion_cliente_crm(
                            empresa_cliente_id=int(rc_cli), factura_id=rc_fac, tipo=rc_tipo,
                            canal=rc_can, responsable=usuario_actual["nombre_completo"],
                            descripcion=rc_desc, proxima_accion=rc_prox,
                        )
                        if ok_r:
                            _reset_form_y_avisar("form_cf_reclamacion", msg_r)
                            st.rerun()
                        else:
                            st.error(msg_r)

        st.subheader("Historial de Reclamaciones y Seguimiento")
        if rec_df.empty:
            st.info("No hay reclamaciones registradas.")
        else:
            for _, rr in rec_df.iterrows():
                est_r = str(rr["estado"])
                ico_r = {"ABIERTA": "🔴", "ESCALADA": "🚨", "EN_SEGUIMIENTO": "🟡", "RESUELTA": "✅"}.get(est_r, "⚪")
                with st.container(border=True):
                    c_r1, c_r2 = st.columns([2.2, 1.1], vertical_alignment="center")
                    c_r1.markdown(
                        f"{ico_r} **{rr['codigo']}** · **{rr['empresa_cliente']}** · Factura: `{rr['numero_factura']}`<br>"
                        f"<small style='color:#64748b;'>{rr['fecha_reclamacion']} · {rr['tipo']} vía {rr['canal']} · Responsable: {rr['responsable']}</small><br>"
                        f"{_html_cf.escape(str(rr['descripcion']))}"
                        + (f"<br><small style='color:#0369a1;'><b>Próxima acción:</b> {_html_cf.escape(str(rr['proxima_accion']))}</small>" if str(rr.get("proxima_accion") or "").strip() else ""),
                        unsafe_allow_html=True,
                    )
                    with c_r2:
                        if puede_editar_cf:
                            ne_r = st.selectbox(
                                "Estado",
                                ESTADOS_RECLAMACION_CRM,
                                index=ESTADOS_RECLAMACION_CRM.index(est_r) if est_r in ESTADOS_RECLAMACION_CRM else 0,
                                key=f"cf_rec_est_{rr['id']}",
                                label_visibility="collapsed",
                            )
                            if ne_r != est_r:
                                if st.button("Actualizar", key=f"cf_rec_upd_{rr['id']}", use_container_width=True):
                                    actualizar_estado_reclamacion_crm(int(rr["id"]), ne_r)
                                    st.rerun()
                        if str(rr.get("telefono_cliente") or "").strip():
                            wa_msg = f"Estimado cliente {rr['empresa_cliente']}, le escribimos de SERVIP SECURITY en seguimiento a la factura {rr['numero_factura']} ({rr['tipo']}). Quedamos atentos."
                            st.link_button("📲 WhatsApp Cobranza", construir_url_whatsapp_directo(str(rr["telefono_cliente"]), wa_msg), use_container_width=True)

    # ==========================================================================
    # SUBVISTA 6: RENTABILIDAD POR CLIENTE
    # ==========================================================================
    elif cf_subvista == "rentabilidad":
        st.subheader(f"Análisis de Rentabilidad y Cobranza por Cliente ({moneda_cod})")
        st.caption("Cálculo sincronizado con **💼 Contabilidad y Finanzas → Reportes y Costos** (incluye salarios, aporte patronal y gastos directos por puesto/cliente).")
        gast_cf_sync = cargar_gastos_operativos()
        pct_pat_est = float(cfg_portal.get("pct_aporte_patronal", 16.29))
        _, df_rent_eur = calcular_costos_puestos_y_clientes(
            puestos_df, cli_df, fichajes_df, gast_cf_sync, fac_df,
            pct_pat_est, moneda_cod, moneda_tasa, tasa_sec_a_prin, moneda_sec_cod, moneda_sec_activa,
            prorratear_gastos_fijos=False,
        )
        if df_rent_eur.empty:
            st.info("No hay datos suficientes para calcular rentabilidad.")
        else:
            df_rent = pd.DataFrame({
                "Cliente": df_rent_eur["Cliente"],
                "Servicios Activos": df_rent_eur["Servicios"],
                "Horas Trabajadas": df_rent_eur["Horas"],
                "Ingresos Base": df_rent_eur["Ingresos_Base_eur"].apply(conv),
                "Facturado (c/IVA)": df_rent_eur["Facturado_Total_eur"].apply(conv),
                "Cobrado": df_rent_eur["Cobrado_eur"].apply(conv),
                "Por Cobrar": df_rent_eur["Por_Cobrar_eur"].apply(conv),
                "Coste Personal (+Patr.)": df_rent_eur["Costo_Personal_eur"].apply(conv),
                "Gastos Directos": df_rent_eur["Gastos_Directos_eur"].apply(conv),
                "Margen Neto": df_rent_eur["Beneficio_Neto_eur"].apply(conv),
                "Margen %": df_rent_eur["Margen_pct"],
                "Eficiencia Cobro %": df_rent_eur["Eficiencia_Cobro_pct"],
            })
            rk1, rk2, rk3, rk4 = st.columns(4)
            tot_ing_r = float(df_rent["Ingresos Base"].sum())
            tot_cos_r = float((df_rent["Coste Personal (+Patr.)"] + df_rent["Gastos Directos"]).sum())
            tot_mar_r = float(df_rent["Margen Neto"].sum())
            pct_mar_g = (tot_mar_r / tot_ing_r * 100.0) if tot_ing_r > 0 else 0.0
            rk1.metric("Ingresos Base Clientes", _fmt_prin(tot_ing_r))
            rk2.metric("Costo Total (Pers. + Gastos)", _fmt_prin(tot_cos_r))
            rk3.metric("Margen Neto Total", _fmt_prin(tot_mar_r), f"{pct_mar_g:.1f}% margen")
            rk4.metric("Cartera por Cobrar", _fmt_prin(float(df_rent["Por Cobrar"].sum())))

            fig_r = go.Figure()
            fig_r.add_trace(go.Bar(name="Ingresos Base", x=df_rent["Cliente"], y=df_rent["Ingresos Base"], marker_color="#0284c7"))
            fig_r.add_trace(go.Bar(name="Costo Total", x=df_rent["Cliente"], y=df_rent["Coste Personal (+Patr.)"] + df_rent["Gastos Directos"], marker_color="#f59e0b"))
            fig_r.add_trace(go.Bar(name="Margen Neto", x=df_rent["Cliente"], y=df_rent["Margen Neto"], marker_color="#16a34a"))
            fig_r.update_layout(
                barmode="group",
                height=310,
                margin=dict(l=50, r=20, t=35, b=40),
                plot_bgcolor="#ffffff",
                paper_bgcolor="#ffffff",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
                yaxis=dict(title=f"Importe ({moneda_sim})", gridcolor="#e2e8f0"),
            )
            try:
                fig_r.update_layout(barcornerradius=8)
            except Exception:
                pass
            st.plotly_chart(fig_r, use_container_width=True, config={"displayModeBar": False})

            df_rent_v = df_rent.copy()
            for cm in ["Ingresos Base", "Facturado (c/IVA)", "Cobrado", "Por Cobrar", "Coste Personal (+Patr.)", "Gastos Directos", "Margen Neto"]:
                df_rent_v[cm] = df_rent_v[cm].apply(_fmt_prin)
            df_rent_v["Margen %"] = df_rent_v["Margen %"].apply(lambda x: f"{x:.1f}%")
            df_rent_v["Eficiencia Cobro %"] = df_rent_v["Eficiencia Cobro %"].apply(lambda x: f"{x:.1f}%")
            st.dataframe(df_rent_v, use_container_width=True, hide_index=True)

            kpis_rent_exp = [
                ("Ingresos Base Clientes", _fmt_prin(tot_ing_r)),
                ("Costo Total (Pers. + Gastos)", _fmt_prin(tot_cos_r)),
                ("Margen Neto Total", f"{_fmt_prin(tot_mar_r)} ({pct_mar_g:.1f}%)"),
                ("Cartera por Cobrar", _fmt_prin(float(df_rent["Por Cobrar"].sum()))),
            ]
            pdf_rent_bytes = generar_reporte_pdf_bytes(
                titulo=f"Rentabilidad y Cobranza por Cliente ({moneda_cod})",
                subtitulo=f"Corte: {hoy_cf.strftime('%d/%m/%Y')}",
                kpis=kpis_rent_exp,
                secciones=[{
                    "titulo": "Desglose Financiero por Cliente",
                    "headers": list(df_rent_v.columns),
                    "rows": df_rent_v.values.tolist(),
                }],
                orientacion="LANDSCAPE",
            )
            xlsx_rent_bytes = generar_reporte_excel_bytes(
                titulo=f"Rentabilidad y Cobranza por Cliente ({moneda_cod})",
                subtitulo=f"Moneda: {moneda_cod} · Corte: {hoy_cf.strftime('%d/%m/%Y')}",
                hojas=[{
                    "nombre": "Rentabilidad Clientes",
                    "titulo": f"Rentabilidad por Cliente ({moneda_cod})",
                    "kpis": kpis_rent_exp,
                    "df": df_rent,
                }],
            )
            exp_r1, exp_r2, _ = st.columns([1.15, 1.15, 1.4])
            exp_r1.download_button(
                "📄 Exportar Rentabilidad (PDF)",
                data=pdf_rent_bytes,
                file_name=f"rentabilidad_clientes_{hoy_cf.strftime('%Y%m')}.pdf",
                mime="application/pdf",
                key="cf_dl_rent_pdf",
                type="primary",
                use_container_width=True,
            )
            exp_r2.download_button(
                "📊 Exportar Rentabilidad (Excel)",
                data=xlsx_rent_bytes,
                file_name=f"rentabilidad_clientes_{hoy_cf.strftime('%Y%m')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="cf_dl_rent_xlsx",
                use_container_width=True,
            )


elif modulo_key == "dashboard_costes":
    etq_dc_mon = f"{moneda_cod} · {moneda_sec_cod}" if moneda_sec_activa else moneda_cod
    st.title(f"⏱️ Control de Horas Extra por Vigilante ({etq_dc_mon})")
    cerrados = fichajes_df[fichajes_df["estado"] == "CERRADO"].copy()
    if cerrados.empty:
        st.info("No hay turnos cerrados todavía.")
    else:
        dc_mon_modo = "PRINCIPAL"
        if moneda_sec_activa:
            dc_mon_modo = st.radio(
                "💱 Moneda de visualización:",
                ["PRINCIPAL", "SECUNDARIA"],
                horizontal=True,
                format_func=lambda m: MONEDAS_DISPONIBLES[moneda_cod]["nombre"] if m == "PRINCIPAL" else MONEDAS_DISPONIBLES[moneda_sec_cod]["nombre"],
                key="dc_mon_modo_sel",
            )
        _conv_dc = conv_sec if dc_mon_modo == "SECUNDARIA" else conv
        _fmt_dc = fmt_mon_sec if dc_mon_modo == "SECUNDARIA" else fmt_mon

        total_ord = cerrados["horas_ordinarias"].sum()
        total_ext = cerrados["horas_extra"].sum()
        total_noc = cerrados["horas_nocturnas"].sum()
        total_coste_ext = cerrados["pago_extra"].sum()
        pct_extra = (total_ext / (total_ord + total_ext)) * 100 if (total_ord + total_ext) > 0 else 0
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Horas Ordinarias", f"{total_ord:.1f} h")
        k2.metric("Horas Extra", f"{total_ext:.1f} h", f"{pct_extra:.1f}% del total", delta_color="inverse")
        k3.metric("Horas Nocturnas", f"{total_noc:.1f} h")
        k4.metric("Sobrecoste Horas Extra", _fmt_dc(total_coste_ext))

        c1, c2 = st.columns(2)
        with c1:
            por_emp = cerrados.groupby("empleado", as_index=False)[["horas_ordinarias", "horas_extra"]].sum()
            st.plotly_chart(px.bar(por_emp, x="empleado", y=["horas_ordinarias", "horas_extra"], title="Horas Ordinarias vs. Extra por Vigilante", barmode="stack"), use_container_width=True)
        with c2:
            por_noc = cerrados.groupby("empleado", as_index=False)[["horas_nocturnas", "pago_extra"]].sum()
            por_noc["Sobrecoste Extra"] = por_noc["pago_extra"].apply(_conv_dc)
            st.plotly_chart(px.bar(por_noc, x="empleado", y="horas_nocturnas", title="Horas Nocturnas Acumuladas por Vigilante", labels={"horas_nocturnas": "Horas Nocturnas (h)", "empleado": "Vigilante"}), use_container_width=True)

        if permisos.get("finanzas_contabilidad", False):
            if st.button("💼 Ver Costo Real por Puesto y Rentabilidad por Cliente → Contabilidad y Finanzas", key="dc_go_ctb_costos", type="primary"):
                st.session_state["modulo_key"] = "finanzas_contabilidad"
                st.session_state["fin_subvista"] = "reportes"
                st.rerun()


elif modulo_key == "prediccion_ml":
    st.title("🧠 Predicción de Rotación (Random Forest)")
    df_riesgo, metricas_ml, importancias_df, modelo_ml = predecir_riesgo_plantilla()
    m1, m2, m3, m4 = st.columns(4)
    criticos = int((df_riesgo["riesgo_rotacion_pct"] >= 50).sum()) if not df_riesgo.empty else 0
    riesgo_prom = float(df_riesgo["riesgo_rotacion_pct"].mean()) if not df_riesgo.empty else 0.0
    m1.metric("Riesgo Alto/Crítico", f"{criticos} / {len(df_riesgo)}")
    m2.metric("Riesgo Promedio", f"{riesgo_prom:.1f} %")
    m3.metric("ROC-AUC Modelo", f"{metricas_ml['roc_auc']:.3f}")
    m4.metric("Precisión Validación", f"{metricas_ml['accuracy'] * 100:.1f} %")
    c1, c2 = st.columns([3, 2])
    with c1:
        fig_r = px.bar(df_riesgo, x="riesgo_rotacion_pct", y="nombre", orientation="h", color="riesgo_rotacion_pct", color_continuous_scale=["#2ecc71", "#f1c40f", "#e67e22", "#e74c3c"], range_color=[0, 100], title="Riesgo de Rotación por Vigilante (%)")
        fig_r.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_r, use_container_width=True)
    with c2:
        fig_i = px.bar(importancias_df, x="importancia_pct", y="variable", orientation="h", title="Peso de cada factor (%)")
        fig_i.update_layout(yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_i, use_container_width=True)
    st.dataframe(df_riesgo[["codigo", "nombre", "nivel_riesgo", "riesgo_rotacion_pct", "horas_extra_30d", "distancia_domicilio_km", "faltas_30d", "factores_clave"]], use_container_width=True, hide_index=True)


elif modulo_key == "control_herramientas":
    st.title("🧰 Control de Herramientas")
    st.caption("Administra el inventario por cantidades, asigna una o varias unidades a cada vigilante y emite actas de entrega.")

    inv_h_df, asig_h_df = cargar_inventario_y_asignaciones_herramientas()

    c_hf1, c_hf2, c_hf3, c_hf4 = st.columns(4)
    cat_hf = c_hf1.selectbox(
        "Categoría",
        ["Todas"] + sorted(inv_h_df["categoria"].dropna().unique().tolist()) if not inv_h_df.empty else ["Todas"],
    )
    est_hf = c_hf2.selectbox("Estado de Stock", ["Todos", "Disponible", "Parcial", "Asignada", "Mantenimiento"])
    emp_hf = c_hf3.selectbox(
        "Asignada a vigilante",
        ["Todos", "Sin asignaciones"] + empleados_df["nombre"].tolist(),
    )
    q_hf = c_hf4.text_input("Buscar herramienta / código / serie", placeholder="Ej. Radio, HER-001...")

    df_h = inv_h_df.copy()
    if not df_h.empty:
        if cat_hf != "Todas":
            df_h = df_h[df_h["categoria"] == cat_hf]
        if est_hf != "Todos":
            df_h = df_h[df_h["estado"] == est_hf]
        if emp_hf == "Sin asignaciones":
            df_h = df_h[df_h["cantidad_asignada"] == 0]
        elif emp_hf != "Todos":
            ids_con_emp = set(
                asig_h_df[asig_h_df["nombre_empleado"] == emp_hf]["herramienta_id"].astype(int).tolist()
            ) if not asig_h_df.empty else set()
            df_h = df_h[df_h["id"].isin(ids_con_emp)]
        if q_hf.strip():
            ql = q_hf.strip().lower()
            df_h = df_h[df_h.apply(lambda r: ql in str(r).lower(), axis=1)]

    total_ud = int(inv_h_df["cantidad_total"].sum()) if not inv_h_df.empty else 0
    disp_ud = int(inv_h_df["cantidad_disponible"].sum()) if not inv_h_df.empty else 0
    asig_ud = int(inv_h_df["cantidad_asignada"].sum()) if not inv_h_df.empty else 0
    mant_ud = int(inv_h_df["cantidad_mantenimiento"].sum()) if not inv_h_df.empty else 0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Unidades en Inventario", total_ud, f"{len(inv_h_df)} referencias")
    m2.metric("Disponibles en Almacén", disp_ud)
    m3.metric("Asignadas a Vigilantes", asig_ud)
    m4.metric("En Mantenimiento", mant_ud)

    # 1. Asignar / Devolver / Mantenimiento / Ajustar Stock (por cantidad)
    st.subheader("1. Asignar, Devolver o Gestionar Stock por Cantidad")
    with st.container(border=True):
        if inv_h_df.empty:
            st.info("Registra primero una herramienta en el apartado inferior.")
        else:
            ca1, ca2 = st.columns([1.7, 1.2])
            h_sel_id = ca1.selectbox(
                "Herramienta / Equipo",
                inv_h_df["id"].tolist(),
                format_func=lambda hid: (
                    f"{inv_h_df.loc[inv_h_df['id'] == hid, 'codigo'].values[0]} — "
                    f"{inv_h_df.loc[inv_h_df['id'] == hid, 'nombre'].values[0]} "
                    f"(Disp: {int(inv_h_df.loc[inv_h_df['id'] == hid, 'cantidad_disponible'].values[0])} / "
                    f"Total: {int(inv_h_df.loc[inv_h_df['id'] == hid, 'cantidad_total'].values[0])})"
                ),
                key="hf_accion_id",
            )
            h_sel_row = inv_h_df.loc[inv_h_df["id"] == h_sel_id].iloc[0]
            disp_sel = int(h_sel_row["cantidad_disponible"])
            asig_sel = int(h_sel_row["cantidad_asignada"])
            mant_sel = int(h_sel_row["cantidad_mantenimiento"])
            tot_sel = int(h_sel_row["cantidad_total"])

            accion_h = ca2.selectbox(
                "Acción",
                [
                    "Asignar a vigilante",
                    "Devolver de vigilante",
                    "Enviar a mantenimiento",
                    "Sacar de mantenimiento",
                    "Ajustar stock total",
                ],
                key="hf_accion_tipo",
            )

            st.caption(
                f"📦 Stock actual de **{h_sel_row['codigo']} — {h_sel_row['nombre']}**: "
                f"**{tot_sel}** total · **{disp_sel}** disponible(s) · **{asig_sel}** asignada(s) · **{mant_sel}** en mantenimiento."
            )

            if accion_h == "Asignar a vigilante":
                if disp_sel <= 0:
                    st.warning("No hay unidades disponibles en almacén de esta herramienta. Devuelve unidades o amplía el stock total.")
                else:
                    cb1, cb2, cb3, cb4 = st.columns([1.5, 0.85, 1.4, 0.9], vertical_alignment="bottom")
                    vig_asig_id = cb1.selectbox(
                        "Vigilante responsable",
                        empleados_df["id"].tolist(),
                        format_func=lambda eid: (
                            f"{empleados_df.loc[empleados_df['id'] == eid, 'codigo'].values[0]} — "
                            f"{empleados_df.loc[empleados_df['id'] == eid, 'nombre'].values[0]}"
                        ),
                        key="hf_vig_id",
                    )
                    cant_asig = cb2.number_input(
                        "Cantidad a asignar",
                        min_value=1,
                        max_value=disp_sel,
                        value=1,
                        step=1,
                        key=f"hf_cant_asig_{h_sel_id}",
                    )
                    nota_asig = cb3.text_input(
                        "Nota de entrega (opcional)",
                        placeholder="Ej. Con 2 baterías y cargador",
                        key="hf_nota_asig",
                    )
                    if cb4.button("✔ Asignar", key="btn_aplicar_hf_asig", type="primary", use_container_width=True):
                        ok_h, msg_h = asignar_herramienta_cantidad(h_sel_id, vig_asig_id, int(cant_asig), nota_asig)
                        if ok_h:
                            st.success(msg_h)
                            st.rerun()
                        else:
                            st.error(msg_h)

            elif accion_h == "Devolver de vigilante":
                asigs_esta = asig_h_df[asig_h_df["herramienta_id"] == h_sel_id] if not asig_h_df.empty else pd.DataFrame()
                if asigs_esta.empty:
                    st.info("Ningún vigilante tiene asignada esta herramienta actualmente.")
                else:
                    cb1, cb2, cb3 = st.columns([1.9, 1.0, 1.0], vertical_alignment="bottom")
                    vig_dev_id = cb1.selectbox(
                        "Vigilante que devuelve",
                        asigs_esta["empleado_id"].tolist(),
                        format_func=lambda eid: (
                            f"{asigs_esta.loc[asigs_esta['empleado_id'] == eid, 'codigo_empleado'].values[0]} — "
                            f"{asigs_esta.loc[asigs_esta['empleado_id'] == eid, 'nombre_empleado'].values[0]} "
                            f"(tiene {int(asigs_esta.loc[asigs_esta['empleado_id'] == eid, 'cantidad'].values[0])} ud.)"
                        ),
                        key=f"hf_vig_dev_{h_sel_id}",
                    )
                    max_dev = int(asigs_esta.loc[asigs_esta["empleado_id"] == vig_dev_id, "cantidad"].values[0])
                    cant_dev = cb2.number_input(
                        "Cantidad a devolver",
                        min_value=1,
                        max_value=max_dev,
                        value=max_dev,
                        step=1,
                        key=f"hf_cant_dev_{h_sel_id}_{vig_dev_id}",
                    )
                    if cb3.button("↩️ Devolver", key="btn_aplicar_hf_dev", type="primary", use_container_width=True):
                        ok_h, msg_h = devolver_herramienta_cantidad(h_sel_id, vig_dev_id, int(cant_dev))
                        if ok_h:
                            st.success(msg_h)
                            st.rerun()
                        else:
                            st.error(msg_h)

            elif accion_h == "Enviar a mantenimiento":
                if disp_sel <= 0:
                    st.warning("No hay unidades disponibles en almacén para pasar a mantenimiento.")
                else:
                    cb1, cb2 = st.columns([1.2, 1.0], vertical_alignment="bottom")
                    cant_m_env = cb1.number_input(
                        "Cantidad a enviar a mantenimiento",
                        min_value=1,
                        max_value=disp_sel,
                        value=1,
                        step=1,
                        key=f"hf_cant_menv_{h_sel_id}",
                    )
                    if cb2.button("🔧 Enviar a mantenimiento", key="btn_aplicar_hf_menv", type="primary", use_container_width=True):
                        ok_h, msg_h = mover_mantenimiento_herramienta(h_sel_id, int(cant_m_env), enviar=True)
                        if ok_h:
                            st.success(msg_h)
                            st.rerun()
                        else:
                            st.error(msg_h)

            elif accion_h == "Sacar de mantenimiento":
                if mant_sel <= 0:
                    st.info("No hay unidades de esta herramienta en mantenimiento.")
                else:
                    cb1, cb2 = st.columns([1.2, 1.0], vertical_alignment="bottom")
                    cant_m_sal = cb1.number_input(
                        "Cantidad a reincorporar a disponibles",
                        min_value=1,
                        max_value=mant_sel,
                        value=mant_sel,
                        step=1,
                        key=f"hf_cant_msal_{h_sel_id}",
                    )
                    if cb2.button("✅ Reincorporar al almacén", key="btn_aplicar_hf_msal", type="primary", use_container_width=True):
                        ok_h, msg_h = mover_mantenimiento_herramienta(h_sel_id, int(cant_m_sal), enviar=False)
                        if ok_h:
                            st.success(msg_h)
                            st.rerun()
                        else:
                            st.error(msg_h)

            else:
                min_stock_perm = max(1, asig_sel + mant_sel)
                cb1, cb2 = st.columns([1.2, 1.0], vertical_alignment="bottom")
                nuevo_tot_in = cb1.number_input(
                    f"Nuevo stock total (mín. {min_stock_perm})",
                    min_value=min_stock_perm,
                    max_value=10000,
                    value=max(tot_sel, min_stock_perm),
                    step=1,
                    key=f"hf_adj_tot_{h_sel_id}",
                )
                if cb2.button("💾 Actualizar stock", key="btn_aplicar_hf_adj", type="primary", use_container_width=True):
                    ok_h, msg_h = ajustar_stock_total_herramienta(h_sel_id, int(nuevo_tot_in))
                    if ok_h:
                        st.success(msg_h)
                        st.rerun()
                    else:
                        st.error(msg_h)

    # 2. Inventario general y detalle de asignaciones por vigilante
    st.subheader("2. Inventario y Asignaciones por Vigilante")
    tab_inv_gen, tab_asig_vig = st.tabs([
        f"📦 Inventario de Stock ({len(df_h)})",
        f"🦺 Detalle de Asignaciones por Vigilante ({len(asig_h_df)})",
    ])

    with tab_inv_gen:
        mostrar_inv_h = st.toggle(f"👁️ Mostrar tabla de inventario ({len(df_h)} referencias)", value=True, key="tog_show_inv_h")
        if mostrar_inv_h:
            if df_h.empty:
                st.info("No hay herramientas que coincidan con el filtro.")
            else:
                df_h_pag = paginar_df_ui(df_h, "inv_herr", opciones=(10, 20, 50), default_idx=0)
                st.dataframe(
                    df_h_pag[
                        [
                            "codigo", "nombre", "categoria", "marca_modelo", "numero_serie",
                            "cantidad_total", "cantidad_disponible", "cantidad_asignada", "cantidad_mantenimiento",
                            "estado", "asignado_resumen", "notas",
                        ]
                    ].rename(
                        columns={
                            "codigo": "Código",
                            "nombre": "Herramienta",
                            "categoria": "Categoría",
                            "marca_modelo": "Marca / Modelo",
                            "numero_serie": "N.º Serie",
                            "cantidad_total": "Cant. Total",
                            "cantidad_disponible": "Disponibles",
                            "cantidad_asignada": "Asignadas",
                            "cantidad_mantenimiento": "Mant.",
                            "estado": "Estado",
                            "asignado_resumen": "Vigilantes Asignados",
                            "notas": "Observaciones",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

    with tab_asig_vig:
        df_asig_v = asig_h_df.copy()
        if not df_asig_v.empty:
            if cat_hf != "Todas":
                df_asig_v = df_asig_v[df_asig_v["categoria"] == cat_hf]
            if emp_hf not in ("Todos", "Sin asignaciones"):
                df_asig_v = df_asig_v[df_asig_v["nombre_empleado"] == emp_hf]
            if q_hf.strip():
                ql = q_hf.strip().lower()
                df_asig_v = df_asig_v[df_asig_v.apply(lambda r: ql in str(r).lower(), axis=1)]

        mostrar_asig_h = st.toggle(
            f"👁️ Mostrar asignaciones activas ({len(df_asig_v)} registros)",
            value=True,
            key="tog_show_asig_h",
        )
        if mostrar_asig_h:
            if df_asig_v.empty:
                st.info("No hay asignaciones activas que coincidan con el filtro.")
            else:
                df_asig_pag = paginar_df_ui(df_asig_v, "asig_herr", opciones=(10, 20, 50), default_idx=0)
                vista_asig = df_asig_pag.copy()
                vista_asig["Vigilante"] = vista_asig["codigo_empleado"] + " — " + vista_asig["nombre_empleado"]
                vista_asig["Notas"] = vista_asig.apply(
                    lambda r: r["notas_asignacion"] if str(r.get("notas_asignacion") or "").strip() else (r.get("notas_herramienta") or ""),
                    axis=1,
                )
                st.dataframe(
                    vista_asig[
                        ["Vigilante", "codigo", "nombre", "categoria", "marca_modelo", "cantidad", "fecha_asignacion", "Notas"]
                    ].rename(
                        columns={
                            "codigo": "Código",
                            "nombre": "Herramienta",
                            "categoria": "Categoría",
                            "marca_modelo": "Marca / Modelo",
                            "cantidad": "Cantidad",
                            "fecha_asignacion": "Fecha Entrega",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

    # 3. Alta de nueva herramienta (con cantidad total en stock y asignación inicial opcional de N unidades)
    st.subheader("3. Registrar Nueva Herramienta")
    with st.container(border=True):
        _mostrar_aviso_form("form_nueva_herramienta")
        _r_form_nueva_herramienta = _form_rev("form_nueva_herramienta")
        with st.form(f"form_nueva_herramienta_{_r_form_nueva_herramienta}"):
            nh1, nh2, nh3, nh4 = st.columns([0.9, 1.4, 1.2, 0.8])
            h_cod = nh1.text_input("Código *", placeholder=f"HER-{len(inv_h_df) + 1:03d}")
            h_nom = nh2.text_input("Herramienta / Equipo *", placeholder="Ej. Radio UHF, Bastón, Linterna")
            h_cat = nh3.selectbox(
                "Categoría",
                ["Radio y Comunicaciones", "Defensa y Protección", "Telefonía y Movilidad", "Iluminación y Ronda", "Otro"],
            )
            h_cant_tot = nh4.number_input("Cantidad total *", min_value=1, max_value=10000, value=1, step=1)

            nh5, nh6, nh7, nh8 = st.columns([1.1, 1.0, 1.3, 0.8])
            h_mar = nh5.text_input("Marca / Modelo", placeholder="Ej. Motorola / ASP / Samsung")
            h_ser = nh6.text_input("N.º de Serie / Lote", placeholder="Opcional")
            h_emp = nh7.selectbox(
                "Asignación inicial (opcional)",
                [None] + empleados_df["id"].tolist(),
                format_func=lambda x: "Sin asignar (Todo en almacén)" if x is None else (
                    f"{empleados_df.loc[empleados_df['id'] == x, 'codigo'].values[0]} — "
                    f"{empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}"
                ),
            )
            h_cant_ini_asig = nh8.number_input("Cant. a asignar", min_value=1, max_value=10000, value=1, step=1)
            h_not = st.text_input("Notas / Accesorios incluidos", placeholder="Ej. Cargador, funda, batería extra")

            if st.form_submit_button("💾 Guardar Herramienta", type="primary", use_container_width=True):
                if not h_cod.strip() or not h_nom.strip():
                    st.error("Completa el código y el nombre de la herramienta.")
                elif h_emp is not None and int(h_cant_ini_asig) > int(h_cant_tot):
                    st.error(
                        f"No puedes asignar {int(h_cant_ini_asig)} unidad(es) si la cantidad total en inventario es {int(h_cant_tot)}."
                    )
                else:
                    try:
                        conn = get_connection()
                        cur_nh = conn.execute(
                            """
                            INSERT INTO herramientas_personal
                            (codigo, nombre, categoria, marca_modelo, numero_serie, cantidad_total, cantidad_mantenimiento, estado, empleado_id, fecha_asignacion, notas)
                            VALUES (?, ?, ?, ?, ?, ?, 0, 'Disponible', NULL, NULL, ?)
                            """,
                            (
                                h_cod.strip().upper(),
                                h_nom.strip(),
                                h_cat,
                                h_mar.strip(),
                                h_ser.strip(),
                                int(h_cant_tot),
                                h_not.strip(),
                            ),
                        )
                        nuevo_hid = cur_nh.lastrowid
                        if h_emp is not None:
                            conn.execute(
                                """
                                INSERT INTO herramientas_asignaciones (herramienta_id, empleado_id, cantidad, fecha_asignacion, notas)
                                VALUES (?, ?, ?, ?, ?)
                                """,
                                (nuevo_hid, int(h_emp), int(h_cant_ini_asig), date.today().isoformat(), h_not.strip()),
                            )
                            _sincronizar_estado_herramienta(conn, nuevo_hid)
                        conn.commit()
                        conn.close()
                        _reset_form_y_avisar("form_nueva_herramienta", f"Herramienta registrada correctamente con {int(h_cant_tot)} unidad(es) en stock.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Error al guardar herramienta: {exc}")

    # 4. Actas de entrega de herramientas (descarga para firma + carga de constancia firmada)
    st.subheader("4. Acta de Entrega y Constancia Firmada")
    actas_df = cargar_actas_herramientas()

    tab_gen_acta, tab_subir_acta, tab_hist_actas = st.tabs([
        "📄 Generar y Descargar Acta (PDF)",
        "📤 Cargar Acta Firmada",
        "🗂️ Constancias Registradas",
    ])

    with tab_gen_acta:
        with st.container(border=True):
            if empleados_df.empty:
                st.info("No hay vigilantes activos registrados.")
            else:
                st.markdown("**Selecciona el vigilante para generar su documento formal de entrega de herramientas:**")
                vig_acta_id = st.selectbox(
                    "Vigilante",
                    empleados_df["id"].tolist(),
                    format_func=lambda eid: (
                        f"{empleados_df.loc[empleados_df['id'] == eid, 'codigo'].values[0]} — "
                        f"{empleados_df.loc[empleados_df['id'] == eid, 'nombre'].values[0]}"
                    ),
                    key="sel_vig_acta_gen",
                )
                vig_row = empleados_df.loc[empleados_df["id"] == vig_acta_id].iloc[0]
                herr_vig = asig_h_df[asig_h_df["empleado_id"] == vig_acta_id].copy() if not asig_h_df.empty else pd.DataFrame()

                if herr_vig.empty:
                    st.warning(
                        f"**{vig_row['nombre']}** (`{vig_row['codigo']}`) no tiene herramientas asignadas actualmente. "
                        "Asigna primero las herramientas en el punto 1 para poder generar su acta de entrega."
                    )
                else:
                    total_ud_vig = int(herr_vig["cantidad"].sum())
                    st.caption(
                        f"Herramientas asignadas actualmente a **{vig_row['nombre']}**: "
                        f"**{total_ud_vig}** unidad(es) en **{len(herr_vig)}** referencia(s)."
                    )
                    herr_vig["notas"] = herr_vig.apply(
                        lambda r: r["notas_asignacion"] if str(r.get("notas_asignacion") or "").strip() else (r.get("notas_herramienta") or ""),
                        axis=1,
                    )
                    st.dataframe(
                        herr_vig[["codigo", "nombre", "categoria", "marca_modelo", "numero_serie", "cantidad", "fecha_asignacion", "notas"]].rename(
                            columns={
                                "codigo": "Código",
                                "nombre": "Herramienta",
                                "categoria": "Categoría",
                                "marca_modelo": "Marca / Modelo",
                                "numero_serie": "N.º Serie",
                                "cantidad": "Cant.",
                                "fecha_asignacion": "Fecha Entrega",
                                "notas": "Observaciones",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )

                    ids_asig_vig = herr_vig["asignacion_id"].tolist()
                    sel_asig_ids = st.multiselect(
                        "Herramientas a incluir en el acta",
                        ids_asig_vig,
                        default=ids_asig_vig,
                        format_func=lambda aid: (
                            f"{herr_vig.loc[herr_vig['asignacion_id'] == aid, 'codigo'].values[0]} — "
                            f"{herr_vig.loc[herr_vig['asignacion_id'] == aid, 'nombre'].values[0]} "
                            f"(x{int(herr_vig.loc[herr_vig['asignacion_id'] == aid, 'cantidad'].values[0])})"
                        ),
                        key=f"ms_herr_acta_{vig_acta_id}",
                    )

                    obs_acta_gen = st.text_input(
                        "Observaciones adicionales de la entrega (opcional)",
                        placeholder="Ej. Entregado en relevo de turno diurno con cargadores y fundas completas.",
                        key="obs_acta_gen_txt",
                    )

                    if not sel_asig_ids:
                        st.info("Selecciona al menos una herramienta para generar el documento.")
                    else:
                        herr_sel_df = herr_vig[herr_vig["asignacion_id"].isin(sel_asig_ids)].copy()
                        herr_sel_df["estado"] = "Asignada"
                        lista_herr_dict = herr_sel_df.to_dict(orient="records")
                        total_ud_sel = sum(int(r["cantidad"]) for r in lista_herr_dict)
                        resumen_str = ", ".join(
                            f"{r['codigo']} ({r['nombre']} x{int(r['cantidad'])})" for r in lista_herr_dict
                        )
                        cod_acta_preview = f"ACTA-HER-{vig_row['codigo']}-{datetime.now().strftime('%Y%m%d-%H%M')}"
                        fecha_emision_str = datetime.now().strftime("%d/%m/%Y %H:%M")

                        pdf_acta_bytes = generar_acta_herramientas_pdf_bytes(
                            codigo_acta=cod_acta_preview,
                            fecha_emision=fecha_emision_str,
                            empresa_emisora="SERVIP SECURITY",
                            vigilante_codigo=str(vig_row["codigo"]),
                            vigilante_nombre=str(vig_row["nombre"]),
                            vigilante_telefono=str(vig_row.get("telefono") or ""),
                            vigilante_rfid=str(vig_row.get("uid_rfid") or ""),
                            herramientas=lista_herr_dict,
                            responsable_entrega=str(usuario_actual["nombre_completo"]),
                            observaciones=obs_acta_gen,
                        )

                        ca_d1, ca_d2 = st.columns([1.4, 1.1])
                        ca_d1.download_button(
                            label=f"⬇️ Descargar Acta de Entrega PDF ({vig_row['codigo']} · {total_ud_sel} ud.)",
                            data=pdf_acta_bytes,
                            file_name=f"{cod_acta_preview}.pdf",
                            mime="application/pdf",
                            type="primary",
                            use_container_width=True,
                        )
                        if ca_d2.button(
                            "📌 Registrar emisión (Pendiente de firma)",
                            key="btn_reg_emision_acta",
                            use_container_width=True,
                            help="Guarda el folio del acta en seguimiento como 'Pendiente de firma' hasta que subas la copia firmada.",
                        ):
                            try:
                                cod_unico = f"ACTA-HER-{vig_row['codigo']}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
                                registrar_acta_emitida(
                                    codigo_acta=cod_unico,
                                    empleado_id=vig_acta_id,
                                    herramientas_resumen=resumen_str,
                                    cantidad=total_ud_sel,
                                    observaciones=obs_acta_gen,
                                    registrado_por=usuario_actual["username"],
                                )
                                st.success(f"Emisión registrada ({cod_unico}) en estado Pendiente de firma.")
                                st.rerun()
                            except Exception as exc:
                                st.error(f"No se pudo registrar la emisión: {exc}")

    with tab_subir_acta:
        with st.container(border=True):
            st.markdown("**Sube el documento firmado por el vigilante (PDF escaneado o foto JPG/PNG) para que quede constancia formal:**")
            pendientes_df = actas_df[actas_df["estado"] == "PENDIENTE_FIRMA"] if not actas_df.empty else pd.DataFrame()

            modo_carga_opts = ["Registrar carga directa para un vigilante"]
            if not pendientes_df.empty:
                modo_carga_opts.insert(0, "Vincular a un acta emitida pendiente de firma")

            modo_carga = st.radio("Modo de registro", modo_carga_opts, horizontal=True, key="modo_carga_acta")

            acta_vinc_id = None
            vig_sub_id = None
            resumen_auto = ""
            cant_auto = 0

            if modo_carga == "Vincular a un acta emitida pendiente de firma" and not pendientes_df.empty:
                acta_vinc_id = st.selectbox(
                    "Selecciona el acta pendiente",
                    pendientes_df["id"].tolist(),
                    format_func=lambda aid: (
                        f"{pendientes_df.loc[pendientes_df['id'] == aid, 'codigo_acta'].values[0]} — "
                        f"{pendientes_df.loc[pendientes_df['id'] == aid, 'nombre_empleado'].values[0]} "
                        f"({pendientes_df.loc[pendientes_df['id'] == aid, 'cantidad_herramientas'].values[0]} ud.)"
                    ),
                    key="sel_acta_pend_subir",
                )
                row_p = pendientes_df.loc[pendientes_df["id"] == acta_vinc_id].iloc[0]
                vig_sub_id = int(row_p["empleado_id"])
                st.caption(f"📋 Herramientas incluidas en este folio: {row_p['herramientas_resumen']}")
            else:
                vig_sub_id = st.selectbox(
                    "Vigilante que firmó el documento",
                    empleados_df["id"].tolist(),
                    format_func=lambda eid: (
                        f"{empleados_df.loc[empleados_df['id'] == eid, 'codigo'].values[0]} — "
                        f"{empleados_df.loc[empleados_df['id'] == eid, 'nombre'].values[0]}"
                    ),
                    key="sel_vig_subir_acta",
                )
                herr_v_sub = asig_h_df[asig_h_df["empleado_id"] == vig_sub_id] if not asig_h_df.empty else pd.DataFrame()
                if not herr_v_sub.empty:
                    resumen_auto = ", ".join(
                        f"{r['codigo']} ({r['nombre']} x{int(r['cantidad'])})" for _, r in herr_v_sub.iterrows()
                    )
                    cant_auto = int(herr_v_sub["cantidad"].sum())
                    st.caption(f"📋 Se vinculará a las {cant_auto} unidad(es) asignadas actualmente: {resumen_auto}")
                else:
                    resumen_auto = "Dotación recibida según documento adjunto"
                    cant_auto = 0
                    st.caption("ℹ️ Este vigilante no tiene herramientas activas en tabla; se guardará la constancia adjunta.")

            archivo_subido = st.file_uploader(
                "Archivo firmado por el vigilante (PDF, JPG o PNG)",
                type=["pdf", "jpg", "jpeg", "png"],
                key="uploader_acta_firmada",
            )
            obs_carga = st.text_input(
                "Nota de archivo (opcional)",
                placeholder="Ej. Firmado y verificado por supervisión.",
                key="obs_carga_acta",
            )

            if st.button("📤 Guardar Constancia Firmada en el Portal", key="btn_subir_acta_firmada", type="primary", use_container_width=True):
                if archivo_subido is None:
                    st.error("Selecciona primero el archivo PDF o imagen del documento firmado.")
                else:
                    ok_ac, msg_ac = adjuntar_constancia_firmada(
                        acta_id=acta_vinc_id,
                        empleado_id=vig_sub_id,
                        file_bytes=archivo_subido.getvalue(),
                        nombre_archivo=archivo_subido.name,
                        herramientas_resumen_fallback=resumen_auto,
                        cantidad_fallback=cant_auto,
                        observaciones=obs_carga,
                        registrado_por=usuario_actual["username"],
                    )
                    if ok_ac:
                        st.success(msg_ac)
                        st.rerun()
                    else:
                        st.error(msg_ac)

    with tab_hist_actas:
        with st.container(border=True):
            if actas_df.empty:
                st.info("Todavía no hay actas ni constancias firmadas registradas en el portal.")
            else:
                fa1, fa2 = st.columns(2)
                vig_f_acta = fa1.selectbox(
                    "Filtrar por vigilante",
                    ["Todos"] + sorted(actas_df["nombre_empleado"].dropna().unique().tolist()),
                    key="filt_vig_hist_acta",
                )
                est_f_acta = fa2.selectbox(
                    "Estado",
                    ["Todos", "FIRMADA", "PENDIENTE_FIRMA"],
                    format_func=lambda s: {"Todos": "Todos", "FIRMADA": "✅ Firmada", "PENDIENTE_FIRMA": "⏳ Pendiente de firma"}[s],
                    key="filt_est_hist_acta",
                )

                df_ac_v = actas_df.copy()
                if vig_f_acta != "Todos":
                    df_ac_v = df_ac_v[df_ac_v["nombre_empleado"] == vig_f_acta]
                if est_f_acta != "Todos":
                    df_ac_v = df_ac_v[df_ac_v["estado"] == est_f_acta]

                if df_ac_v.empty:
                    st.info("No hay constancias que coincidan con el filtro.")
                else:
                    tabla_ac = df_ac_v.copy()
                    tabla_ac["Vigilante"] = tabla_ac["codigo_empleado"] + " — " + tabla_ac["nombre_empleado"]
                    tabla_ac["Estado"] = tabla_ac["estado"].map(
                        {"FIRMADA": "✅ Firmada", "PENDIENTE_FIRMA": "⏳ Pendiente"}
                    ).fillna(tabla_ac["estado"])
                    tabla_ac["Emisión"] = tabla_ac["fecha_emision"].apply(formatear_fecha_hora_legible)
                    tabla_ac["Fecha Firma Cargada"] = tabla_ac["fecha_carga_firma"].apply(formatear_fecha_hora_legible)
                    st.dataframe(
                        tabla_ac[
                            [
                                "codigo_acta", "Vigilante", "Estado", "cantidad_herramientas",
                                "herramientas_resumen", "Emisión", "Fecha Firma Cargada",
                                "archivo_firmado_nombre", "registrado_por",
                            ]
                        ].rename(
                            columns={
                                "codigo_acta": "Folio Acta",
                                "cantidad_herramientas": "Unidades",
                                "herramientas_resumen": "Herramientas",
                                "archivo_firmado_nombre": "Archivo Firmado",
                                "registrado_por": "Registrado por",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )

                    st.markdown("**🔍 Consultar o descargar constancia firmada:**")
                    sel_acta_ver_id = st.selectbox(
                        "Selecciona un acta",
                        df_ac_v["id"].tolist(),
                        format_func=lambda aid: (
                            f"{df_ac_v.loc[df_ac_v['id'] == aid, 'codigo_acta'].values[0]} — "
                            f"{df_ac_v.loc[df_ac_v['id'] == aid, 'nombre_empleado'].values[0]} "
                            f"({'Firmada' if df_ac_v.loc[df_ac_v['id'] == aid, 'estado'].values[0] == 'FIRMADA' else 'Pendiente'})"
                        ),
                        key="sel_acta_consulta_id",
                    )
                    acta_obj = df_ac_v.loc[df_ac_v["id"] == sel_acta_ver_id].iloc[0]
                    ruta_doc = acta_obj.get("archivo_firmado_ruta")

                    cv1, cv2 = st.columns([2.2, 1.0], vertical_alignment="center")
                    if ruta_doc and os.path.exists(ruta_doc):
                        with open(ruta_doc, "rb") as f_bin:
                            datos_doc = f_bin.read()
                        nom_dl = acta_obj.get("archivo_firmado_nombre") or os.path.basename(ruta_doc)
                        ext_doc = os.path.splitext(ruta_doc)[1].lower()
                        mime_doc = (
                            "application/pdf"
                            if ext_doc == ".pdf"
                            else ("image/png" if ext_doc == ".png" else "image/jpeg")
                        )
                        cv1.download_button(
                            label=f"⬇️ Descargar constancia firmada ({nom_dl})",
                            data=datos_doc,
                            file_name=nom_dl,
                            mime=mime_doc,
                            type="primary",
                            use_container_width=True,
                        )
                        if ext_doc in (".png", ".jpg", ".jpeg"):
                            st.image(datos_doc, caption=f"Constancia firmada — {acta_obj['codigo_acta']}", use_container_width=True)
                    else:
                        cv1.info("Esta acta aún está pendiente de carga de documento firmado.")

                    if usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO"):
                        if cv2.button("🗑️ Eliminar registro", key=f"btn_del_acta_{sel_acta_ver_id}", use_container_width=True):
                            eliminar_acta_herramienta(int(sel_acta_ver_id))
                            st.success("Registro de acta eliminado.")
                            st.rerun()


elif modulo_key == "control_disciplinario":
    import html as _html_disc

    st.title("⚖️ Control de Incidencias y Disciplina Laboral")
    st.caption(
        "Registra, adjunta evidencias, aplica medidas disciplinarias, da seguimiento por estado "
        "y consulta el historial completo de incidencias por empleado."
    )

    if "ultimo_wa_link" not in st.session_state:
        st.session_state["ultimo_wa_link"] = ""

    es_gestor_infracciones = usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO")
    puede_editar_disc = usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO", "SUPERVISOR")

    tipos_inf_rows = listar_tipos_infraccion()
    opciones_infraccion = [r["nombre"] for r in tipos_inf_rows]
    df_disc_all = cargar_todas_faltas_disciplinarias()
    emps_all_disc = cargar_todos_empleados_rrhh()
    usuarios_sup_disc = [
        u for u in listar_usuarios()
        if u["rol"] in ("ADMIN", "ADMIN_INTERNO", "SUPERVISOR") and int(u.get("activo") or 0) == 1
    ]

    # Contadores para navegación superior
    n_disc_ab = int((df_disc_all["estado_seguimiento"].fillna("ABIERTA") != "CERRADA").sum()) if not df_disc_all.empty else 0
    disc_vistas = ["panel", "registrar", "historial", "catalogo"]
    disc_etq = {
        "panel": f"📊 Panel y Seguimiento ({n_disc_ab})" if n_disc_ab > 0 else "📊 Panel y Seguimiento",
        "registrar": "➕ Registrar Incidencia",
        "historial": "👤 Historial por Empleado",
        "catalogo": "⚙️ Catálogo y Avisos",
    }
    if st.session_state.get("disc_subvista") not in disc_vistas:
        st.session_state["disc_subvista"] = "panel"

    dnav_cols = st.columns(len(disc_vistas), gap="small")
    for idx_dv, dv_k in enumerate(disc_vistas):
        if dnav_cols[idx_dv].button(
            disc_etq[dv_k],
            key=f"disc_nav_{dv_k}",
            type="primary" if st.session_state["disc_subvista"] == dv_k else "secondary",
            use_container_width=True,
        ):
            st.session_state["disc_subvista"] = dv_k
            st.rerun()

    disc_subvista = st.session_state["disc_subvista"]

    # ==========================================================================
    # SUBVISTA 1: PANEL DE CONTROL Y SEGUIMIENTO DE INCIDENCIAS LABORALES
    # ==========================================================================
    if disc_subvista == "panel":
        tot_d = len(df_disc_all)
        ab_d = int((df_disc_all["estado_seguimiento"].fillna("ABIERTA") != "CERRADA").sum()) if tot_d > 0 else 0
        grav_d = int(df_disc_all["gravedad"].isin(["Grave", "Muy Grave"]).sum()) if tot_d > 0 else 0
        cerr_d = tot_d - ab_d
        reinc_d = int((df_disc_all.groupby("empleado_id").size() >= 2).sum()) if tot_d > 0 else 0

        dk1, dk2, dk3, dk4, dk5 = st.columns(5)
        dk1.metric("Total Incidencias", tot_d)
        dk2.metric("Abiertas / Seguimiento", ab_d)
        dk3.metric("Graves / Muy Graves", grav_d)
        dk4.metric("Empleados Reincidentes", reinc_d, help="Empleados con 2 o más incidencias registradas")
        dk5.metric("Casos Cerrados", f"{cerr_d} ({round(cerr_d / tot_d * 100) if tot_d else 0}%)")

        if df_disc_all.empty:
            st.info("No hay incidencias laborales registradas todavía. Usa **➕ Registrar Incidencia** para cargar la primera.")
        else:
            # Analítica visual compacta (Top Tipos + Incidencias por Servicio/Puesto)
            g_d1, g_d2 = st.columns(2, gap="medium")
            with g_d1:
                with st.container(border=True):
                    grp_t = df_disc_all.groupby("tipo", as_index=False).size().rename(columns={"size": "Cantidad"}).sort_values("Cantidad", ascending=True).tail(8)
                    fig_dt = px.bar(
                        grp_t, x="Cantidad", y="tipo", orientation="h",
                        title="Incidencias por Tipo",
                        labels={"tipo": "", "Cantidad": "Casos"},
                        color_discrete_sequence=["#0284c7"],
                    )
                    fig_dt.update_layout(height=255, margin=dict(l=10, r=18, t=38, b=28), plot_bgcolor="#ffffff", paper_bgcolor="#ffffff")
                    st.plotly_chart(fig_dt, use_container_width=True, config={"displayModeBar": False})

            with g_d2:
                with st.container(border=True):
                    grp_p = df_disc_all.groupby(["puesto", "gravedad"], as_index=False).size().rename(columns={"size": "Cantidad"})
                    fig_dp = px.bar(
                        grp_p, x="puesto", y="Cantidad", color="gravedad", barmode="stack",
                        title="Incidencias por Servicio / Puesto y Gravedad",
                        labels={"puesto": "", "Cantidad": "Casos", "gravedad": "Gravedad"},
                        color_discrete_map={"Leve": "#38bdf8", "Grave": "#f59e0b", "Muy Grave": "#ef4444"},
                    )
                    fig_dp.update_layout(height=255, margin=dict(l=10, r=18, t=38, b=36), plot_bgcolor="#ffffff", paper_bgcolor="#ffffff", legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1.0))
                    st.plotly_chart(fig_dp, use_container_width=True, config={"displayModeBar": False})

            # Bandeja de seguimiento y gestión
            st.subheader("📋 Bandeja de Incidencias y Seguimiento Activo")
            with st.container(border=True):
                bf1, bf2, bf3 = st.columns(3)
                cd_per = bf1.selectbox("Período (Fecha del Hecho)", OPCIONES_PERIODO_HIST, index=0, key="cd_filt_per")
                cd_est = bf2.selectbox(
                    "Estado de seguimiento",
                    ["Todos", "Solo Activas (sin cerrar)"] + ESTADOS_DISCIPLINA,
                    format_func=lambda v: ETIQUETAS_ESTADO_DISC.get(v, v),
                    key="cd_filt_est",
                )
                cd_grav = bf3.selectbox("Gravedad", ["Todas", "Leve", "Grave", "Muy Grave"], key="cd_filt_grav")

                bf4, bf5, bf6 = st.columns(3)
                cd_vig = bf4.selectbox("Empleado involucrado", ["Todos"] + sorted(df_disc_all["empleado"].dropna().unique().tolist()), key="cd_filt_vig")
                cd_pue = bf5.selectbox("Servicio / Puesto", ["Todos"] + sorted(df_disc_all["puesto"].dropna().unique().tolist()), key="cd_filt_pue")
                cd_q = bf6.text_input("🔍 Buscar", placeholder="Código, tipo, medida, supervisor o descripción...", key="cd_filt_q")

                cd_d1 = cd_d2 = None
                if cd_per == "Rango personalizado":
                    cdd1, cdd2 = st.columns(2)
                    cd_d1 = cdd1.date_input("Desde", value=date.today() - timedelta(days=30), key="cd_d1")
                    cd_d2 = cdd2.date_input("Hasta", value=date.today(), min_value=cd_d1, key="cd_d2")

                df_d_fil = aplicar_filtro_periodo(df_disc_all, "fecha", cd_per, cd_d1, cd_d2)
                if cd_est == "Solo Activas (sin cerrar)":
                    df_d_fil = df_d_fil[df_d_fil["estado_seguimiento"].fillna("ABIERTA") != "CERRADA"]
                elif cd_est != "Todos":
                    df_d_fil = df_d_fil[df_d_fil["estado_seguimiento"].fillna("ABIERTA") == cd_est]
                if cd_grav != "Todas":
                    df_d_fil = df_d_fil[df_d_fil["gravedad"] == cd_grav]
                if cd_vig != "Todos":
                    df_d_fil = df_d_fil[df_d_fil["empleado"] == cd_vig]
                if cd_pue != "Todos":
                    df_d_fil = df_d_fil[df_d_fil["puesto"] == cd_pue]
                if cd_q.strip():
                    qcd = cd_q.strip().lower()
                    df_d_fil = df_d_fil[
                        df_d_fil["codigo"].fillna("").str.lower().str.contains(qcd, na=False)
                        | df_d_fil["empleado"].str.lower().str.contains(qcd, na=False)
                        | df_d_fil["tipo"].str.lower().str.contains(qcd, na=False)
                        | df_d_fil["medida_adoptada"].fillna("").str.lower().str.contains(qcd, na=False)
                        | df_d_fil["supervisor_reporta"].fillna("").str.lower().str.contains(qcd, na=False)
                        | df_d_fil["descripcion"].fillna("").str.lower().str.contains(qcd, na=False)
                    ]

                t_cd1, t_cd2, t_cd3 = st.columns([1.4, 0.75, 0.75], vertical_alignment="center")
                modo_vista_cd = t_cd1.radio("Vista", ["🗂️ Tarjetas con Seguimiento", "📋 Tabla Resumen"], horizontal=True, key="cd_modo_vista")
                df_d_exp = df_d_fil.copy()
                if not df_d_exp.empty:
                    df_d_exp["Fecha y Hora"] = df_d_exp["fecha"].apply(formatear_fecha_hora_legible)
                    df_d_exp["Estado"] = df_d_exp["estado_seguimiento"].fillna("ABIERTA")
                    df_d_exp_out = df_d_exp[
                        ["codigo", "Fecha y Hora", "empleado", "puesto", "empresa_cliente", "tipo", "gravedad", "supervisor_reporta", "medida_adoptada", "Estado", "descripcion"]
                    ].rename(columns={
                        "codigo": "Código", "empleado": "Empleado", "puesto": "Servicio / Puesto",
                        "empresa_cliente": "Cliente", "tipo": "Incidencia", "gravedad": "Gravedad",
                        "supervisor_reporta": "Reportado por", "medida_adoptada": "Medida Adoptada",
                        "descripcion": "Descripción",
                    })
                else:
                    df_d_exp_out = pd.DataFrame(columns=["Código", "Fecha y Hora", "Empleado", "Servicio / Puesto", "Cliente", "Incidencia", "Gravedad", "Reportado por", "Medida Adoptada", "Estado", "Descripción"])
                t_cd2.download_button(
                    "📄 PDF",
                    data=generar_reporte_pdf_bytes(
                        titulo="Registro de Incidencias y Disciplina Laboral",
                        subtitulo=f"Total filtrado: {len(df_d_exp_out)} caso(s)",
                        secciones=[{"titulo": "Incidencias Laborales", "headers": list(df_d_exp_out.columns), "rows": df_d_exp_out.values.tolist()}],
                        orientacion="LANDSCAPE",
                    ),
                    file_name=f"incidencias_disciplina_{date.today().strftime('%Y%m%d')}.pdf",
                    mime="application/pdf",
                    key="cd_dl_fil_pdf",
                    type="primary",
                    use_container_width=True,
                )
                t_cd3.download_button(
                    "📊 Excel",
                    data=generar_reporte_excel_bytes(
                        titulo="Registro de Incidencias y Disciplina Laboral",
                        subtitulo=f"Total filtrado: {len(df_d_exp_out)} caso(s)",
                        hojas=[{"nombre": "Incidencias Laborales", "df": df_d_exp_out}],
                    ),
                    file_name=f"incidencias_disciplina_{date.today().strftime('%Y%m%d')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="cd_dl_fil_xlsx",
                    use_container_width=True,
                )

                if df_d_fil.empty:
                    st.info("No hay incidencias que coincidan con el filtro aplicado.")
                elif modo_vista_cd == "📋 Tabla Resumen":
                    df_d_pag = paginar_df_ui(df_d_fil, "cd_tbl", opciones=(10, 20, 50), default_idx=0).copy()
                    df_d_pag["Fecha y Hora"] = df_d_pag["fecha"].apply(formatear_fecha_hora_legible)
                    df_d_pag["Estado"] = df_d_pag["estado_seguimiento"].fillna("ABIERTA").map(ETIQUETAS_ESTADO_DISC).fillna("🔴 Abierta")
                    df_d_pag["Evidencia"] = df_d_pag["evidencia_nombre"].fillna("").apply(lambda s: f"📎 {s}" if str(s).strip() else "—")
                    st.dataframe(
                        df_d_pag[
                            ["codigo", "Fecha y Hora", "empleado", "puesto", "empresa_cliente", "tipo", "gravedad", "supervisor_reporta", "medida_adoptada", "Estado", "Evidencia"]
                        ].rename(
                            columns={
                                "codigo": "Código", "empleado": "Empleado", "puesto": "Servicio / Puesto",
                                "empresa_cliente": "Cliente", "tipo": "Incidencia", "gravedad": "Gravedad",
                                "supervisor_reporta": "Reportado por", "medida_adoptada": "Medida Adoptada",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    df_d_pag = paginar_df_ui(df_d_fil, "cd_cards", opciones=(5, 10, 20), default_idx=0)
                    for _, fr in df_d_pag.iterrows():
                        fid_i = int(fr["id"])
                        cod_i = str(fr.get("codigo") or f"INC-LAB-{fid_i:04d}")
                        est_i = str(fr.get("estado_seguimiento") or "ABIERTA")
                        est_lbl_i = ETIQUETAS_ESTADO_DISC.get(est_i, est_i)
                        grav_i = str(fr.get("gravedad") or "Leve")
                        sym_g = {"Muy Grave": "🔴", "Grave": "🟠", "Leve": "🔵"}.get(grav_i, "🔵")
                        med_i = str(fr.get("medida_adoptada") or "Pendiente de definir")
                        sup_i = str(fr.get("supervisor_reporta") or "Supervisión")
                        f_leg_i = formatear_fecha_hora_legible(fr.get("fecha"))
                        ev_ruta_i = fr.get("evidencia_ruta")
                        ev_nom_i = str(fr.get("evidencia_nombre") or "")
                        tiene_ev = bool(ev_ruta_i and os.path.exists(str(ev_ruta_i)))

                        hdr_exp = f"{sym_g} **{cod_i}** · **{fr['empleado']}** (`{fr['cod_empleado']}`) — {fr['tipo']} · {f_leg_i} · {est_lbl_i}"
                        with st.expander(hdr_exp, expanded=(est_i != "CERRADA" and len(df_d_pag) <= 3)):
                            st.markdown(
                                f"**👤 Empleado:** {_html_disc.escape(str(fr['empleado']))} (`{fr['cod_empleado']}`) &nbsp;·&nbsp; "
                                f"**📍 Servicio:** {_html_disc.escape(str(fr['puesto']))} ({_html_disc.escape(str(fr['localidad']))} · {_html_disc.escape(str(fr['empresa_cliente']))})<br>"
                                f"**🗓️ Fecha y hora:** {f_leg_i} &nbsp;·&nbsp; **🛡️ Reportado por:** {_html_disc.escape(sup_i)} &nbsp;·&nbsp; "
                                f"**⚖️ Gravedad:** {grav_i} &nbsp;·&nbsp; **📌 Medida:** {_html_disc.escape(med_i)}",
                                unsafe_allow_html=True,
                            )
                            st.markdown(f"<div class='notif-body'>{_html_disc.escape(str(fr.get('descripcion') or ''))}</div>", unsafe_allow_html=True)
                            if str(fr.get("detalle_medida") or "").strip():
                                st.markdown(
                                    f"<div class='ack-note'><b>Detalle de la medida adoptada:</b> {_html_disc.escape(str(fr['detalle_medida']))}</div>",
                                    unsafe_allow_html=True,
                                )

                            # Evidencia adjunta (vista previa o descarga)
                            if tiene_ev:
                                ext_ev = os.path.splitext(str(ev_ruta_i))[1].lower()
                                ev_c1, ev_c2 = st.columns([1.8, 1.0], vertical_alignment="center")
                                ev_c1.caption(f"📎 Evidencia adjunta: **{ev_nom_i or os.path.basename(str(ev_ruta_i))}**")
                                with open(str(ev_ruta_i), "rb") as _fev:
                                    ev_bytes_dl = _fev.read()
                                mime_ev = "application/pdf" if ext_ev == ".pdf" else "image/jpeg"
                                ev_c2.download_button(
                                    "⬇️ Descargar Evidencia",
                                    data=ev_bytes_dl,
                                    file_name=ev_nom_i or os.path.basename(str(ev_ruta_i)),
                                    mime=mime_ev,
                                    key=f"cd_dl_ev_{fid_i}",
                                    use_container_width=True,
                                )
                                if ext_ev in (".jpg", ".jpeg", ".png"):
                                    if st.checkbox("🖼️ Ver imagen adjunta", value=False, key=f"cd_show_img_{fid_i}"):
                                        st.image(str(ev_ruta_i), width=360)

                            # Bitácora de seguimiento
                            log_df = cargar_seguimiento_falta(fid_i)
                            if not log_df.empty:
                                st.markdown("**🕒 Historial de Seguimiento:**")
                                for _, lr in log_df.head(5).iterrows():
                                    st.caption(
                                        f"• `{formatear_fecha_hora_legible(lr['fecha'])}` · **{lr['autor']}** → "
                                        f"**{ETIQUETAS_ESTADO_DISC.get(str(lr['estado_nuevo']), lr['estado_nuevo'])}** "
                                        f"({lr['medida_adoptada']}) — {lr['comentario']}"
                                    )

                            # Actualizar medida / estado / adjuntar evidencia
                            if puede_editar_disc:
                                st.markdown("---")
                                su1, su2 = st.columns([1.15, 1.15])
                                idx_med = MEDIDAS_DISCIPLINARIAS.index(med_i) if med_i in MEDIDAS_DISCIPLINARIAS else 0
                                new_med = su1.selectbox("Medida adoptada", MEDIDAS_DISCIPLINARIAS, index=idx_med, key=f"cd_med_{fid_i}")
                                idx_est = ESTADOS_DISCIPLINA.index(est_i) if est_i in ESTADOS_DISCIPLINA else 0
                                new_est = su2.selectbox(
                                    "Estado de seguimiento",
                                    ESTADOS_DISCIPLINA,
                                    index=idx_est,
                                    format_func=lambda s: ETIQUETAS_ESTADO_DISC.get(s, s),
                                    key=f"cd_est_{fid_i}",
                                )
                                new_det_m = st.text_input(
                                    "Detalle de la medida (ej. días de suspensión, monto reposición, acta firmada)",
                                    value=str(fr.get("detalle_medida") or ""),
                                    key=f"cd_detm_{fid_i}",
                                )
                                new_nota = st.text_input(
                                    "Nota de seguimiento para bitácora",
                                    placeholder="Ej. Se realizó reunión con el vigilante y firmó compromiso...",
                                    key=f"cd_nota_{fid_i}",
                                )
                                new_ev = st.file_uploader(
                                    "Adjuntar / reemplazar evidencia (JPG, PNG o PDF - opcional)",
                                    type=["jpg", "jpeg", "png", "pdf"],
                                    key=f"cd_up_ev_{fid_i}",
                                )
                                b_cd1, b_cd2, b_cd3 = st.columns([1.4, 1.1, 0.85])
                                if b_cd1.button("💾 Guardar Seguimiento", key=f"cd_save_seg_{fid_i}", type="primary", use_container_width=True):
                                    ok_u, msg_u = actualizar_seguimiento_disciplinario(
                                        falta_id=fid_i,
                                        nuevo_estado=new_est,
                                        nueva_medida=new_med,
                                        detalle_medida=new_det_m,
                                        comentario_seguimiento=new_nota,
                                        actor_nombre=usuario_actual["nombre_completo"],
                                        evidencia_bytes=new_ev.getvalue() if new_ev else None,
                                        evidencia_nombre=new_ev.name if new_ev else "",
                                    )
                                    if ok_u:
                                        st.success(msg_u)
                                        st.rerun()
                                    else:
                                        st.error(msg_u)

                                tel_emp_i = str(fr.get("telefono_empleado") or "").strip()
                                if tel_emp_i:
                                    wa_txt_i = (
                                        f"Aviso Disciplinario ({cod_i}) - SERVIP SECURITY: "
                                        f"{fr['empleado']}, incidencia '{fr['tipo']}' ({grav_i}) en {fr['puesto']} ({f_leg_i}). "
                                        f"Medida: {med_i}. Estado: {est_i}."
                                    )
                                    b_cd2.link_button("📲 Aviso WhatsApp", construir_url_whatsapp_directo(tel_emp_i, wa_txt_i), use_container_width=True)
                                if b_cd3.button("👤 Historial", key=f"cd_go_hist_{fid_i}", use_container_width=True):
                                    st.session_state["disc_hist_emp_id"] = int(fr["empleado_id"])
                                    st.session_state["disc_subvista"] = "historial"
                                    st.rerun()
                                if es_gestor_infracciones:
                                    if st.button("🗑️ Eliminar registro", key=f"cd_del_reg_{fid_i}"):
                                        eliminar_falta_disciplinaria(fid_i)
                                        st.success("Registro disciplinario eliminado.")
                                        st.rerun()

    # ==========================================================================
    # SUBVISTA 2: REGISTRAR INCIDENCIA LABORAL (TODOS LOS CAMPOS REQUERIDOS)
    # ==========================================================================
    elif disc_subvista == "registrar":
        st.subheader("Registrar Nueva Incidencia Laboral / Disciplinaria")
        prefill = st.session_state.get("disc_prefill") or {}
        if prefill:
            st.info("🔗 Datos precargados desde **🚨 Novedades de Puestos**. Revisa el tipo, medida y estado antes de guardar.")

        if empleados_df.empty or puestos_df.empty:
            st.warning("Necesitas tener empleados y puestos registrados para crear una incidencia.")
        else:
            emp_ids_r = empleados_df["id"].tolist()
            idx_emp_pf = emp_ids_r.index(prefill["empleado_id"]) if prefill.get("empleado_id") in emp_ids_r else 0
            pue_ids_r = puestos_df["id"].tolist()
            idx_pue_pf = pue_ids_r.index(prefill["puesto_id"]) if prefill.get("puesto_id") in pue_ids_r else 0

            sup_opts_nom = [f"{u['nombre_completo']} ({u['rol']})" for u in usuarios_sup_disc]
            sup_opts_ids = [int(u["id"]) for u in usuarios_sup_disc]
            if int(usuario_actual["id"]) in sup_opts_ids:
                idx_sup_def = sup_opts_ids.index(int(usuario_actual["id"]))
            else:
                sup_opts_nom.insert(0, usuario_actual["nombre_completo"])
                sup_opts_ids.insert(0, int(usuario_actual["id"]))
                idx_sup_def = 0

            with st.container(border=True):
                _mostrar_aviso_form("form_falta_v8")
                _r_form_falta_v8 = _form_rev("form_falta_v8")
                with st.form(f"form_falta_v8_{_r_form_falta_v8}"):
                    c1, c2 = st.columns(2)
                    f_emp = c1.selectbox(
                        "👤 Empleado involucrado *",
                        emp_ids_r,
                        index=idx_emp_pf,
                        format_func=lambda x: f"{empleados_df.loc[empleados_df['id'] == x, 'codigo'].values[0]} — {empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}",
                    )
                    f_puesto = c2.selectbox(
                        "📍 Servicio / Puesto donde ocurrió *",
                        pue_ids_r,
                        index=idx_pue_pf,
                        format_func=lambda x: (
                            f"[{puestos_df.loc[puestos_df['id'] == x, 'localidad'].values[0]}] "
                            f"{puestos_df.loc[puestos_df['id'] == x, 'nombre'].values[0]} — "
                            f"{puestos_df.loc[puestos_df['id'] == x, 'empresa_nombre'].values[0]}"
                        ),
                    )

                    ahora_ref = datetime.now().replace(second=0, microsecond=0)
                    c3, c4, c5 = st.columns([1.0, 1.0, 1.2])
                    f_fecha_hecho = c3.date_input("📅 Fecha del suceso *", value=ahora_ref.date(), max_value=date.today())
                    f_hora_hecho = c4.time_input("🕒 Hora del suceso *", value=ahora_ref.time(), step=timedelta(minutes=5))
                    idx_sup_sel = c5.selectbox("🛡️ Supervisor que reporta *", list(range(len(sup_opts_nom))), index=idx_sup_def, format_func=lambda i: sup_opts_nom[i])

                    c6, c7, c8 = st.columns([1.3, 0.9, 1.1])
                    f_tipo = c6.selectbox("🏷️ Tipo de incidencia / infracción *", opciones_infraccion)
                    f_grav = c7.selectbox("⚠️ Gravedad *", ["Leve", "Grave", "Muy Grave"], index=0)
                    f_est_ini = c8.selectbox(
                        "📌 Estado de seguimiento *",
                        ESTADOS_DISCIPLINA,
                        index=0,
                        format_func=lambda s: ETIQUETAS_ESTADO_DISC.get(s, s),
                    )

                    c9, c10 = st.columns([1.2, 1.4])
                    f_med = c9.selectbox("⚖️ Medida adoptada *", MEDIDAS_DISCIPLINARIAS, index=0)
                    f_det_med = c10.text_input("Detalle de la medida (opcional)", placeholder="Ej. Amonestación escrita firmada / 1 día sin sueldo / reposición de radio...")

                    f_desc = st.text_area(
                        "📝 Descripción detallada de lo sucedido *",
                        value=str(prefill.get("descripcion") or ""),
                        height=110,
                        placeholder="Describe hechos, testigos, horario exacto, afectación al cliente o equipo dañado...",
                    )

                    c11, c12 = st.columns([1.4, 1.0], vertical_alignment="bottom")
                    f_evidencia = c11.file_uploader("📎 Evidencias o documentos adjuntos (JPG, PNG o PDF - opcional)", type=["jpg", "jpeg", "png", "pdf"])
                    canal_noti = c12.selectbox(
                        "📲 Notificar al empleado por",
                        ["Telegram + WhatsApp", "Solo WhatsApp", "Solo Telegram", "Sin enviar aviso ahora"],
                    )

                    if st.form_submit_button("💾 Registrar Incidencia y Guardar Seguimiento", type="primary", use_container_width=True):
                        fecha_hecho_dt = datetime.combine(f_fecha_hecho, f_hora_hecho)
                        sup_uid_sel = sup_opts_ids[int(idx_sup_sel)]
                        sup_nom_sel = sup_opts_nom[int(idx_sup_sel)].split(" (")[0]
                        emp_r = empleados_df.loc[empleados_df["id"] == f_emp].iloc[0]
                        puesto_r = puestos_df.loc[puestos_df["id"] == f_puesto].iloc[0]
                        desc_limpia = f_desc.strip() or "Sin observaciones adicionales."

                        falta_id, cod_inc = registrar_incidencia_disciplinaria(
                            empleado_id=int(f_emp),
                            puesto_id=int(f_puesto),
                            fecha_hecho_dt=fecha_hecho_dt,
                            tipo=f_tipo,
                            gravedad=f_grav,
                            descripcion=desc_limpia,
                            supervisor_usuario_id=sup_uid_sel,
                            supervisor_reporta=sup_nom_sel,
                            medida_adoptada=f_med,
                            detalle_medida=f_det_med,
                            estado_seguimiento=f_est_ini,
                            evidencia_bytes=f_evidencia.getvalue() if f_evidencia else None,
                            evidencia_nombre=f_evidencia.name if f_evidencia else "",
                        )

                        resumen_canales = []
                        wa_url_generado = ""
                        fecha_msg_legible = fecha_hecho_dt.strftime("%d/%m/%Y %H:%M")

                        if canal_noti in ("Telegram + WhatsApp", "Solo Telegram"):
                            res_tg = enviar_notificacion_telegram(
                                empleado_id=int(f_emp),
                                empleado_nombre=emp_r["nombre"],
                                puesto_nombre=puesto_r["nombre"],
                                tipo_falta=f_tipo,
                                gravedad=f_grav,
                                descripcion=desc_limpia,
                                fecha_iso=fecha_msg_legible,
                                chat_id=emp_r["telegram_chat_id"],
                                falta_id=falta_id,
                                bot_token=telegram_token,
                            )
                            resumen_canales.append(f"Telegram: {res_tg['estado']} ({res_tg['codigo_acuse']})")

                        if canal_noti in ("Telegram + WhatsApp", "Solo WhatsApp"):
                            res_wa = enviar_notificacion_whatsapp(
                                empleado_id=int(f_emp),
                                empleado_nombre=emp_r["nombre"],
                                puesto_nombre=puesto_r["nombre"],
                                tipo_falta=f_tipo,
                                gravedad=f_grav,
                                descripcion=desc_limpia,
                                fecha_iso=fecha_msg_legible,
                                telefono=emp_r["telefono"],
                                falta_id=falta_id,
                            )
                            wa_url_generado = res_wa.get("wa_link", "")
                            resumen_canales.append(f"WhatsApp: {res_wa['estado']}")

                        st.session_state.pop("disc_prefill", None)
                        st.session_state["ultimo_wa_link"] = wa_url_generado
                        extra_c = (" — " + " | ".join(resumen_canales)) if resumen_canales else ""
                        _reset_form_y_avisar("form_falta_v8", f"✅ Incidencia {cod_inc} registrada ({fecha_msg_legible}){extra_c}")
                        st.rerun()

                if st.session_state.get("ultimo_wa_link"):
                    st.link_button("📲 Abrir aviso preparado en WhatsApp", st.session_state["ultimo_wa_link"], use_container_width=True)

    # ==========================================================================
    # SUBVISTA 3: HISTORIAL DE INCIDENCIAS POR EMPLEADO (EXPEDIENTE DISCIPLINARIO)
    # ==========================================================================
    elif disc_subvista == "historial":
        st.subheader("Historial Completo de Incidencias por Empleado")
        if emps_all_disc.empty:
            st.info("No hay empleados registrados.")
        else:
            emp_ids_all_d = emps_all_disc["id"].tolist()
            emp_pre_id = st.session_state.get("disc_hist_emp_id")
            idx_he = emp_ids_all_d.index(emp_pre_id) if emp_pre_id in emp_ids_all_d else 0

            h_top1, h_top2 = st.columns([2.2, 1.0], vertical_alignment="bottom")
            emp_hist_id = h_top1.selectbox(
                "Seleccionar empleado (incluye activos e históricos)",
                emp_ids_all_d,
                index=idx_he,
                format_func=lambda eid: (
                    f"{emps_all_disc.loc[emps_all_disc['id'] == eid, 'codigo'].values[0]} — "
                    f"{emps_all_disc.loc[emps_all_disc['id'] == eid, 'nombre'].values[0]} "
                    f"({emps_all_disc.loc[emps_all_disc['id'] == eid, 'estado_laboral'].values[0]})"
                ),
                key="disc_sel_hist_emp",
            )
            st.session_state["disc_hist_emp_id"] = int(emp_hist_id)
            emp_h_row = emps_all_disc.loc[emps_all_disc["id"] == emp_hist_id].iloc[0]

            if permisos.get("control_personal", False):
                if h_top2.button("🪪 Ver Expediente RRHH 360°", key="disc_go_rrhh_360", use_container_width=True):
                    st.session_state["modulo_key"] = "control_personal"
                    st.session_state["rrhh_vista"] = "expediente"
                    st.session_state["rrhh_emp_sel_id"] = int(emp_hist_id)
                    st.rerun()

            df_he = df_disc_all[df_disc_all["empleado_id"] == int(emp_hist_id)].copy() if not df_disc_all.empty else pd.DataFrame()
            tot_he = len(df_he)
            grav_he = int(df_he["gravedad"].isin(["Grave", "Muy Grave"]).sum()) if tot_he > 0 else 0
            ab_he = int((df_he["estado_seguimiento"].fillna("ABIERTA") != "CERRADA").sum()) if tot_he > 0 else 0
            niv_reinc = "🟢 Expediente Limpio" if tot_he == 0 else ("🟡 Atención (1)" if tot_he == 1 and grav_he == 0 else ("🔴 Reincidente / Riesgo" if (tot_he >= 3 or grav_he >= 2) else "🟠 Seguimiento"))
            ult_he = formatear_fecha_hora_legible(df_he.iloc[0]["fecha"]) if tot_he > 0 else "—"

            hk1, hk2, hk3, hk4, hk5 = st.columns(5)
            hk1.metric("Total Incidencias", tot_he)
            hk2.metric("Graves / Muy Graves", grav_he)
            hk3.metric("Abiertas / Seguimiento", ab_he)
            hk4.metric("Nivel Disciplinario", niv_reinc)
            hk5.metric("Último Registro", ult_he)

            if df_he.empty:
                st.success(f"✅ **{emp_h_row['nombre']}** (`{emp_h_row['codigo']}`) no registra incidencias laborales ni faltas disciplinarias.")
            else:
                he_v = df_he.copy()
                he_v["Fecha y Hora"] = he_v["fecha"].apply(formatear_fecha_hora_legible)
                he_v["Estado"] = he_v["estado_seguimiento"].fillna("ABIERTA").map(ETIQUETAS_ESTADO_DISC).fillna("🔴 Abierta")
                he_v["Evidencia"] = he_v["evidencia_nombre"].fillna("").apply(lambda s: f"📎 {s}" if str(s).strip() else "—")
                st.dataframe(
                    he_v[
                        ["codigo", "Fecha y Hora", "puesto", "empresa_cliente", "tipo", "gravedad", "supervisor_reporta", "medida_adoptada", "detalle_medida", "Estado", "Evidencia", "descripcion"]
                    ].rename(
                        columns={
                            "codigo": "Código", "puesto": "Servicio / Puesto", "empresa_cliente": "Cliente",
                            "tipo": "Tipo de Incidencia", "gravedad": "Gravedad", "supervisor_reporta": "Reportado por",
                            "medida_adoptada": "Medida Adoptada", "detalle_medida": "Detalle Medida", "descripcion": "Descripción",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

                col_h_g, col_h_exp = st.columns([2.2, 1.0], vertical_alignment="bottom")
                grp_he = df_he.groupby("tipo", as_index=False).size().rename(columns={"size": "Cantidad"}).sort_values("Cantidad", ascending=True)
                fig_he = px.bar(grp_he, x="Cantidad", y="tipo", orientation="h", title=f"Desglose de Incidencias — {emp_h_row['nombre']}", labels={"tipo": "", "Cantidad": "Veces"}, color_discrete_sequence=["#f59e0b"])
                fig_he.update_layout(height=230, margin=dict(l=10, r=15, t=36, b=24), plot_bgcolor="#ffffff", paper_bgcolor="#ffffff")
                col_h_g.plotly_chart(fig_he, use_container_width=True, config={"displayModeBar": False})
                df_he_exp = he_v[
                    ["codigo", "Fecha y Hora", "puesto", "empresa_cliente", "tipo", "gravedad", "supervisor_reporta", "medida_adoptada", "detalle_medida", "Estado", "descripcion"]
                ].rename(columns={
                    "codigo": "Código", "puesto": "Servicio / Puesto", "empresa_cliente": "Cliente",
                    "tipo": "Tipo Incidencia", "gravedad": "Gravedad", "supervisor_reporta": "Reportado por",
                    "medida_adoptada": "Medida Adoptada", "detalle_medida": "Detalle Medida", "descripcion": "Descripción",
                })
                kpis_he_exp = [
                    ("Empleado", f"{emp_h_row['nombre']} ({emp_h_row['codigo']})"),
                    ("Total Incidencias", str(tot_he)),
                    ("Graves / Muy Graves", str(grav_he)),
                    ("Abiertas", str(ab_he)),
                ]
                col_h_exp.download_button(
                    f"📄 Exportar PDF ({emp_h_row['codigo']})",
                    data=generar_reporte_pdf_bytes(
                        titulo=f"Historial Disciplinario - {emp_h_row['nombre']}",
                        subtitulo=f"Código: {emp_h_row['codigo']} · Nivel: {niv_reinc}",
                        kpis=kpis_he_exp,
                        secciones=[{"titulo": "Registro Cronológico de Incidencias", "headers": list(df_he_exp.columns), "rows": df_he_exp.values.tolist()}],
                        orientacion="LANDSCAPE",
                    ),
                    file_name=f"historial_disciplina_{emp_h_row['codigo']}.pdf",
                    mime="application/pdf",
                    key=f"cd_dl_hist_pdf_{emp_h_row['codigo']}",
                    type="primary",
                    use_container_width=True,
                )
                col_h_exp.download_button(
                    f"📊 Exportar Excel ({emp_h_row['codigo']})",
                    data=generar_reporte_excel_bytes(
                        titulo=f"Historial Disciplinario — {emp_h_row['nombre']}",
                        subtitulo=f"Código: {emp_h_row['codigo']}",
                        hojas=[{"nombre": "Historial Empleado", "kpis": kpis_he_exp, "df": df_he_exp}],
                    ),
                    file_name=f"historial_disciplina_{emp_h_row['codigo']}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key=f"cd_dl_hist_xlsx_{emp_h_row['codigo']}",
                    use_container_width=True,
                )

            # Ranking global de reincidencia por empleado
            if not df_disc_all.empty:
                st.subheader("📊 Resumen Comparativo de Incidencias por Empleado")
                rk_rows = []
                for eid_g, grp_e in df_disc_all.groupby("empleado_id"):
                    rk_rows.append({
                        "Código": str(grp_e.iloc[0]["cod_empleado"]),
                        "Empleado": str(grp_e.iloc[0]["empleado"]),
                        "Total Incidencias": len(grp_e),
                        "Leves": int((grp_e["gravedad"] == "Leve").sum()),
                        "Graves / Muy Graves": int(grp_e["gravedad"].isin(["Grave", "Muy Grave"]).sum()),
                        "Abiertas / Seguimiento": int((grp_e["estado_seguimiento"].fillna("ABIERTA") != "CERRADA").sum()),
                        "Tipo Más Frecuente": str(grp_e["tipo"].mode().iloc[0]) if not grp_e["tipo"].mode().empty else "—",
                        "Última Incidencia": formatear_fecha_hora_legible(grp_e.iloc[0]["fecha"]),
                    })
                df_rk = pd.DataFrame(rk_rows).sort_values(["Total Incidencias", "Graves / Muy Graves"], ascending=[False, False])
                st.dataframe(df_rk, use_container_width=True, hide_index=True)

    # ==========================================================================
    # SUBVISTA 4: CATÁLOGO DE TIPOS DE INCIDENCIA Y CONTACTOS DE AVISO
    # ==========================================================================
    elif disc_subvista == "catalogo":
        c_cat1, c_cat2 = st.columns(2, gap="medium")

        with c_cat1:
            st.subheader("🏷️ Catálogo de Tipos de Incidencia")
            with st.container(border=True):
                st.dataframe(
                    pd.DataFrame([{"Tipo de Incidencia / Infracción": r["nombre"]} for r in tipos_inf_rows]),
                    use_container_width=True,
                    hide_index=True,
                )
                if es_gestor_infracciones:
                    _mostrar_aviso_form("form_nuevo_tipo_infraccion")
                    _r_form_nuevo_tipo_infraccion = _form_rev("form_nuevo_tipo_infraccion")
                    with st.form(f"form_nuevo_tipo_infraccion_{_r_form_nuevo_tipo_infraccion}"):
                        cn1, cn2 = st.columns([2.3, 1.0], vertical_alignment="bottom")
                        nuevo_tipo_txt = cn1.text_input("Nueva opción de incidencia", placeholder="Ej. Uso inadecuado de vehículo...")
                        if cn2.form_submit_button("➕ Agregar", type="primary", use_container_width=True):
                            ok_ti, msg_ti = agregar_tipo_infraccion(nuevo_tipo_txt)
                            if ok_ti:
                                _reset_form_y_avisar("form_nuevo_tipo_infraccion", msg_ti)
                                st.rerun()
                            else:
                                st.error(msg_ti)

                    tipos_editables = [r for r in tipos_inf_rows if r.get("id") is not None]
                    if len(tipos_editables) > 1:
                        ce1, ce2 = st.columns([2.3, 1.0], vertical_alignment="bottom")
                        tipo_del_id = ce1.selectbox(
                            "Retirar opción del catálogo",
                            [r["id"] for r in tipos_editables],
                            format_func=lambda tid: next(r["nombre"] for r in tipos_editables if r["id"] == tid),
                            key="sel_del_tipo_inf",
                        )
                        if ce2.button("🗑️ Quitar", key="btn_del_tipo_inf", use_container_width=True):
                            eliminar_tipo_infraccion(tipo_del_id)
                            st.success("Opción retirada del catálogo.")
                            st.rerun()
                else:
                    st.caption("Solo Admin Principal y Admin Interno pueden modificar el catálogo de tipos.")

        with c_cat2:
            st.subheader("📲 Contactos de Notificación (Telegram / WhatsApp)")
            with st.container(border=True):
                if empleados_df.empty:
                    st.info("No hay empleados activos.")
                else:
                    with st.form("form_contacto_noti"):
                        c_emp = st.selectbox(
                            "Empleado",
                            empleados_df["id"].tolist(),
                            format_func=lambda x: (
                                f"{empleados_df.loc[empleados_df['id'] == x, 'codigo'].values[0]} — "
                                f"{empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}"
                            ),
                        )
                        emp_sel_row = empleados_df.loc[empleados_df["id"] == c_emp].iloc[0]
                        actual_chat = emp_sel_row["telegram_chat_id"] or ""
                        actual_tel = emp_sel_row["telefono"] or ""
                        nuevo_chat = st.text_input("Telegram Chat ID", value=actual_chat, placeholder="Ej. 123456789")
                        nuevo_tel = st.text_input("Teléfono WhatsApp (con código país)", value=actual_tel, placeholder="Ej. +18095550101 / +34600111222")
                        if st.form_submit_button("💾 Guardar datos de contacto", type="primary", use_container_width=True):
                            conn = get_connection()
                            conn.execute(
                                "UPDATE empleados SET telegram_chat_id = ?, telefono = ? WHERE id = ?",
                                (nuevo_chat.strip(), nuevo_tel.strip(), c_emp),
                            )
                            conn.commit()
                            conn.close()
                            st.success("Datos de Telegram y WhatsApp guardados.")
                            st.rerun()

elif modulo_key == "enviar_notificaciones":
    st.title("📢 Enviar Notificaciones")
    st.caption(
        "Redacta informaciones generales o comunicados operativos para los vigilantes. "
        "Al presionar Enviar, aparecerán automáticamente en la sección Notificaciones del Portal del Vigilante."
    )

    if st.session_state.pop("_reset_form_notif_gen", False):
        st.session_state["ng_titulo_in"] = ""
        st.session_state["ng_mensaje_in"] = ""

    locs_noti = sorted(
        set(puestos_df["localidad"].dropna().tolist())
        | set(localidades_df["nombre"].dropna().tolist())
    )
    if not locs_noti:
        locs_noti = ["Sevilla"]

    # 1. Redactar y enviar nueva notificación
    st.subheader("1. Redactar Información General para Vigilantes")
    with st.container(border=True):
        c_n1, c_n2 = st.columns([1.4, 1.0])
        alcance_ui = c_n1.selectbox(
            "Dirigido a",
            ["TODOS", "LOCALIDAD", "VIGILANTE"],
            format_func=lambda a: {
                "TODOS": "👥 Todos los vigilantes (Información general)",
                "LOCALIDAD": "📍 Vigilantes de una localidad específica",
                "VIGILANTE": "🦺 Un vigilante específico",
            }[a],
            key="ng_alcance_sel",
        )
        prioridad_ui = c_n2.selectbox(
            "Prioridad del aviso",
            ["Informativo", "Importante", "Urgente"],
            format_func=lambda p: {
                "Informativo": "🔵 Informativo",
                "Importante": "🟠 Importante",
                "Urgente": "🔴 Urgente",
            }[p],
            key="ng_prio_sel",
        )

        loc_dest_sel = "Todas"
        emp_dest_sel = None
        if alcance_ui == "LOCALIDAD":
            zona_u_act = usuario_actual.get("localidad_asignada", "Todas")
            idx_l_def = locs_noti.index(zona_u_act) if zona_u_act in locs_noti else 0
            loc_dest_sel = st.selectbox("Localidad destinataria", locs_noti, index=idx_l_def, key="ng_loc_dest")
        elif alcance_ui == "VIGILANTE":
            if empleados_df.empty:
                st.warning("No hay vigilantes activos registrados.")
            else:
                emp_dest_sel = st.selectbox(
                    "Vigilante destinatario",
                    empleados_df["id"].tolist(),
                    format_func=lambda eid: (
                        f"{empleados_df.loc[empleados_df['id'] == eid, 'codigo'].values[0]} — "
                        f"{empleados_df.loc[empleados_df['id'] == eid, 'nombre'].values[0]}"
                    ),
                    key="ng_emp_dest",
                )

        ng_titulo = st.text_input(
            "Asunto / Título *",
            placeholder="Ej. Actualización de protocolo de relevo, Horario especial de evento...",
            key="ng_titulo_in",
        )
        ng_mensaje = st.text_area(
            "Mensaje / Información general *",
            placeholder="Escribe aquí toda la información que deseas comunicar a los vigilantes...",
            height=150,
            key="ng_mensaje_in",
        )

        if st.button("📤 Enviar", key="btn_enviar_notif_general", type="primary", use_container_width=True):
            ok_ng, msg_ng = crear_notificacion_general(
                titulo=ng_titulo,
                mensaje=ng_mensaje,
                prioridad=prioridad_ui,
                alcance=alcance_ui,
                localidad_destino=loc_dest_sel,
                empleado_destino_id=emp_dest_sel,
                usuario_remitente=usuario_actual,
            )
            if ok_ng:
                st.session_state["_reset_form_notif_gen"] = True
                st.session_state["_ultimo_msg_notif_ok"] = msg_ng
                st.rerun()
            else:
                st.error(msg_ng)

        if st.session_state.get("_ultimo_msg_notif_ok"):
            st.success(st.session_state.pop("_ultimo_msg_notif_ok"))

    # 2. Historial de notificaciones enviadas (con filtros, ocultar/mostrar y paginación)
    st.subheader("2. Historial de Notificaciones Enviadas")
    df_env = cargar_notificaciones_generales()

    if df_env.empty:
        st.info("Todavía no se han enviado notificaciones generales a los vigilantes.")
    else:
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Enviadas", len(df_env))
        m2.metric("Generales (Todos)", int((df_env["alcance"] == "TODOS").sum()))
        m3.metric("Confirmaciones de Lectura", int(df_env["total_lecturas"].sum()))

        with st.container(border=True):
            fh1, fh2, fh3 = st.columns([1.05, 0.95, 1.4])
            per_env = fh1.selectbox("Período", OPCIONES_PERIODO_HIST, index=0, key="per_hist_ng")
            p_env = fh2.selectbox("Prioridad", ["Todas", "Urgente", "Importante", "Informativo"], key="p_hist_ng")
            q_env = fh3.text_input("🔍 Buscar en historial", placeholder="Asunto, mensaje o remitente...", key="q_hist_ng")

            env_d1 = env_d2 = None
            if per_env == "Rango personalizado":
                ced1, ced2 = st.columns(2)
                env_d1 = ced1.date_input("Desde", value=date.today() - timedelta(days=30), key="env_ng_d1")
                env_d2 = ced2.date_input("Hasta", value=date.today(), min_value=env_d1, key="env_ng_d2")

            df_env_v = aplicar_filtro_periodo(df_env, "fecha_envio", per_env, env_d1, env_d2)
            if p_env != "Todas":
                df_env_v = df_env_v[df_env_v["prioridad"] == p_env]
            if q_env.strip():
                qe = q_env.strip().lower()
                df_env_v = df_env_v[
                    df_env_v["titulo"].str.lower().str.contains(qe, na=False)
                    | df_env_v["mensaje"].str.lower().str.contains(qe, na=False)
                    | df_env_v["remitente_nombre"].str.lower().str.contains(qe, na=False)
                ]

            mostrar_env_hist = st.toggle(
                f"👁️ Mostrar historial enviado ({len(df_env_v)} de {len(df_env)})",
                value=True,
                key="tog_show_hist_ng",
            )
            if mostrar_env_hist:
                if df_env_v.empty:
                    st.info("No hay notificaciones enviadas que coincidan con el filtro.")
                else:
                    df_env_pag = paginar_df_ui(df_env_v, "hist_ng", opciones=(5, 10, 20, 50), default_idx=1)
                    tabla_env = df_env_pag.copy()
                    tabla_env["Fecha"] = tabla_env["fecha_envio"].apply(formatear_fecha_hora_legible)
                    tabla_env["Destinatario"] = tabla_env.apply(
                        lambda r: (
                            "Todos los vigilantes"
                            if str(r["alcance"]).upper() == "TODOS"
                            else (
                                f"Localidad: {r['localidad_destino']}"
                                if str(r["alcance"]).upper() == "LOCALIDAD"
                                else f"{r.get('codigo_empleado_destino') or ''} {r.get('nombre_empleado_destino') or 'Vigilante'}".strip()
                            )
                        ),
                        axis=1,
                    )
                    tabla_env["Remitente"] = tabla_env["remitente_nombre"] + " (" + tabla_env["remitente_rol"] + ")"
                    st.dataframe(
                        tabla_env[
                            ["Fecha", "titulo", "prioridad", "Destinatario", "Remitente", "total_lecturas", "mensaje"]
                        ].rename(
                            columns={
                                "titulo": "Asunto",
                                "prioridad": "Prioridad",
                                "total_lecturas": "Lecturas",
                                "mensaje": "Mensaje",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )

                    ids_borrables = [
                        int(r["id"])
                        for _, r in df_env_v.iterrows()
                        if usuario_actual["rol"] in ("ADMIN", "ADMIN_INTERNO")
                        or (pd.notna(r.get("remitente_usuario_id")) and int(r["remitente_usuario_id"]) == int(usuario_actual["id"]))
                    ]
                    if ids_borrables:
                        cd1, cd2 = st.columns([2.4, 1.0], vertical_alignment="bottom")
                        del_not_id = cd1.selectbox(
                            "Eliminar un comunicado del tablero de vigilantes",
                            ids_borrables,
                            format_func=lambda nid: next(
                                f"#{nid} — {r['titulo']} ({formatear_fecha_hora_legible(r['fecha_envio'])})"
                                for _, r in df_env_v.iterrows()
                                if int(r["id"]) == nid
                            ),
                            key="sel_del_notif_gen",
                        )
                        if cd2.button("🗑️ Eliminar comunicado", key="btn_del_notif_gen", use_container_width=True):
                            eliminar_notificacion_general(del_not_id)
                            st.success("Comunicado eliminado correctamente.")
                            st.rerun()


elif modulo_key == "gestion_incidencias":
    st.title("🚨 Incidencias de Puestos (Supervisión y Admin)")
    st.caption(
        "Revisa las incidencias reportadas por los vigilantes en sus puestos de trabajo, confirma tu recepción "
        "y analiza tiempos de respuesta y focos repetitivos por garita."
    )

    df_inc_adm = cargar_incidencias_puesto()

    if df_inc_adm.empty:
        st.info("No hay incidencias reportadas por vigilantes todavía.")
    else:
        tab_inc_bandeja, tab_inc_traza = st.tabs([
            "📋 Bandeja y Confirmación",
            "📊 Trazabilidad y Analítica",
        ])

        with tab_inc_bandeja:
            tot_i = len(df_inc_adm)
            pend_sup_i = int((df_inc_adm["recibido_supervisor"] == 0).sum())
            pend_adm_i = int((df_inc_adm["recibido_admin_interno"] == 0).sum())
            resueltas_i = int((df_inc_adm["estado"] == "RESUELTA").sum())

            k1, k2, k3, k4 = st.columns(4)
            k1.metric("Total Incidencias", tot_i)
            k2.metric("Sin Confirmar (Supervisor)", pend_sup_i)
            k3.metric("Sin Confirmar (Admin Int.)", pend_adm_i)
            k4.metric("Resueltas", resueltas_i)

            # Filtros
            f1, f2, f3, f4, f5 = st.columns([1.05, 0.95, 0.9, 1.15, 1.15])
            f_per_i = f1.selectbox("Período", OPCIONES_PERIODO_HIST, index=0, key="filt_inc_per")
            locs_inc = ["Todas"] + sorted(df_inc_adm["localidad"].dropna().unique().tolist())
            zona_def_inc = usuario_actual.get("localidad_asignada", "Todas")
            idx_loc_inc = locs_inc.index(zona_def_inc) if zona_def_inc in locs_inc else 0
            f_loc_i = f2.selectbox("Localidad", locs_inc, index=idx_loc_inc, key="filt_inc_loc")
            f_est_i = f3.selectbox("Estado", ["Todos", "ABIERTA", "EN_REVISION", "RESUELTA"], key="filt_inc_est")
            f_rec_i = f4.selectbox(
                "Confirmación",
                ["Todas", "Pendientes de Supervisor", "Pendientes de Admin Interno", "Confirmadas por ambos"],
                key="filt_inc_rec",
            )
            f_q_i = f5.text_input("🔍 Buscar", placeholder="Vigilante, puesto o asunto...", key="filt_inc_q")

            gi_d1 = gi_d2 = None
            if f_per_i == "Rango personalizado":
                cgi1, cgi2 = st.columns(2)
                gi_d1 = cgi1.date_input("Desde", value=date.today() - timedelta(days=30), key="gi_d1")
                gi_d2 = cgi2.date_input("Hasta", value=date.today(), min_value=gi_d1, key="gi_d2")

            df_inc_fil = aplicar_filtro_periodo(df_inc_adm, "fecha_incidencia", f_per_i, gi_d1, gi_d2)
            if f_loc_i != "Todas":
                df_inc_fil = df_inc_fil[df_inc_fil["localidad"] == f_loc_i]
            if f_est_i != "Todos":
                df_inc_fil = df_inc_fil[df_inc_fil["estado"] == f_est_i]
            if f_rec_i == "Pendientes de Supervisor":
                df_inc_fil = df_inc_fil[df_inc_fil["recibido_supervisor"] == 0]
            elif f_rec_i == "Pendientes de Admin Interno":
                df_inc_fil = df_inc_fil[df_inc_fil["recibido_admin_interno"] == 0]
            elif f_rec_i == "Confirmadas por ambos":
                df_inc_fil = df_inc_fil[
                    (df_inc_fil["recibido_supervisor"] == 1) & (df_inc_fil["recibido_admin_interno"] == 1)
                ]
            if f_q_i.strip():
                qi = f_q_i.strip().lower()
                df_inc_fil = df_inc_fil[
                    df_inc_fil["titulo"].str.lower().str.contains(qi, na=False)
                    | df_inc_fil["descripcion"].str.lower().str.contains(qi, na=False)
                    | df_inc_fil["nombre_empleado"].str.lower().str.contains(qi, na=False)
                    | df_inc_fil["puesto_nombre"].str.lower().str.contains(qi, na=False)
                ]

            t_gi1, t_gi2 = st.columns([1.4, 1.2], vertical_alignment="center")
            mostrar_gi_lista = t_gi1.toggle(
                f"👁️ Mostrar incidencias ({len(df_inc_fil)} encontradas)",
                value=True,
                key="tog_show_gi_list",
            )
            expandir_gi_todas = t_gi2.toggle("📂 Expandir todas", value=False, key="tog_exp_gi_list")

            if mostrar_gi_lista:
                if df_inc_fil.empty:
                    st.info("No hay incidencias que coincidan con el filtro.")
                else:
                    df_inc_pag = paginar_df_ui(df_inc_fil, "gest_inc", opciones=(5, 10, 20, 50), default_idx=0)
                    import html as _html_gi

                    rol_act = usuario_actual["rol"]

                    for _, ir in df_inc_pag.iterrows():
                        iid = int(ir["id"])
                        grav_v = str(ir.get("gravedad") or "Media")
                        cls_g, ico_g, sym_g = {
                            "Crítica": ("notif-urgente", "🔴 Crítica", "🔴"),
                            "Alta": ("notif-urgente", "🟠 Alta", "🟠"),
                            "Media": ("notif-importante", "🟡 Media", "🟡"),
                            "Baja": ("notif-informativo", "🔵 Baja", "🔵"),
                        }.get(grav_v, ("notif-informativo", grav_v, "🔵"))

                        est_v = str(ir.get("estado") or "ABIERTA")
                        cls_e, ico_e = {
                            "ABIERTA": ("notif-nueva", "📌 Abierta"),
                            "EN_REVISION": ("notif-importante", "🔎 En Revisión"),
                            "RESUELTA": ("notif-leida", "✅ Resuelta"),
                        }.get(est_v, ("notif-leida", est_v))

                        sup_rec = int(ir["recibido_supervisor"]) == 1
                        adm_rec = int(ir["recibido_admin_interno"]) == 1

                        sup_badge = (
                            f"<span class='ack-ok'>✅ Supervisor: {_html_gi.escape(str(ir.get('supervisor_nombre') or ''))} "
                            f"({formatear_fecha_hora_legible(ir.get('supervisor_fecha'))})</span>"
                            if sup_rec
                            else "<span class='ack-pend'>⏳ Supervisor: Pendiente de recepción</span>"
                        )
                        adm_badge = (
                            f"<span class='ack-ok'>✅ Admin Interno: {_html_gi.escape(str(ir.get('admin_interno_nombre') or ''))} "
                            f"({formatear_fecha_hora_legible(ir.get('admin_interno_fecha'))})</span>"
                            if adm_rec
                            else "<span class='ack-pend'>⏳ Admin Interno: Pendiente de recepción</span>"
                        )

                        notas_html = ""
                        if str(ir.get("supervisor_nota") or "").strip():
                            notas_html += (
                                f"<div class='ack-note'><b>🛡️ Nota Supervisión:</b> "
                                f"{_html_gi.escape(str(ir['supervisor_nota']))}</div>"
                            )
                        if str(ir.get("admin_interno_nota") or "").strip():
                            notas_html += (
                                f"<div class='ack-note'><b>🧭 Nota Admin Interno:</b> "
                                f"{_html_gi.escape(str(ir['admin_interno_nota']))}</div>"
                            )

                        resumen_gi = (
                            f"{sym_g} **#{iid} — {ir['titulo']}** · 🦺 {ir['nombre_empleado']} · "
                            f"📍 {ir['localidad']} · 🗓️ {formatear_fecha_hora_legible(ir['fecha_incidencia'])} · "
                            f"🛡️ {'✅' if sup_rec else '⏳'} 🧭 {'✅' if adm_rec else '⏳'}"
                        )
                        pend_para_mi = (rol_act == "SUPERVISOR" and not sup_rec) or (rol_act != "SUPERVISOR" and not adm_rec)
                        with st.expander(resumen_gi, expanded=(expandir_gi_todas or (pend_para_mi and len(df_inc_pag) <= 2))):
                            st.markdown(
                                f"""
                                <div class="notif-card-header">
                                    <div class="notif-title">🚨 #{iid} — {_html_gi.escape(str(ir['titulo']))}</div>
                                    <div>
                                        <span class="notif-badge {cls_g}">{ico_g}</span>
                                        <span class="notif-badge {cls_e}">{ico_e}</span>
                                    </div>
                                </div>
                                <div class="notif-meta">
                                    🦺 <b>{_html_gi.escape(str(ir['codigo_empleado']))} — {_html_gi.escape(str(ir['nombre_empleado']))}</b>
                                    &nbsp;·&nbsp; 📍 <b>{_html_gi.escape(str(ir['localidad']))}</b> · {_html_gi.escape(str(ir['puesto_nombre']))}
                                    &nbsp;·&nbsp; 🏷️ {_html_gi.escape(str(ir['categoria']))}
                                    &nbsp;·&nbsp; 🗓️ Suceso: {formatear_fecha_hora_legible(ir['fecha_incidencia'])}
                                </div>
                                <div class="notif-body">{_html_gi.escape(str(ir['descripcion']))}</div>
                                <div class="ack-row">{sup_badge}{adm_badge}</div>
                                {notas_html}
                                """,
                                unsafe_allow_html=True,
                            )

                            ruta_ev = ir.get("evidencia_ruta")
                            if ruta_ev and os.path.exists(ruta_ev):
                                ext_ev = os.path.splitext(ruta_ev)[1].lower()
                                if ext_ev in (".jpg", ".jpeg", ".png"):
                                    if st.checkbox("📷 Ver evidencia adjunta", value=False, key=f"chk_ev_gi_{iid}"):
                                        st.image(ruta_ev, width=380)
                                else:
                                    with open(ruta_ev, "rb") as f_ev:
                                        st.download_button(
                                            "📎 Descargar evidencia adjunta",
                                            data=f_ev.read(),
                                            file_name=os.path.basename(ruta_ev),
                                            key=f"dl_ev_inc_{iid}",
                                        )

                            # Controles de acuse de recibo y seguimiento
                            ca1, ca2, ca3 = st.columns([2.2, 1.1, 1.3], vertical_alignment="bottom")
                            nota_resp = ca1.text_input(
                                "Respuesta / comentario para el vigilante (opcional)",
                                key=f"nota_inc_{iid}",
                                placeholder="Ej. Recibido, enviamos apoyo técnico a la garita...",
                            )
                            est_opts_i = ["ABIERTA", "EN_REVISION", "RESUELTA"]
                            idx_ei = est_opts_i.index(est_v) if est_v in est_opts_i else 0
                            est_nuevo = ca2.selectbox(
                                "Estado",
                                est_opts_i,
                                index=idx_ei,
                                format_func=lambda s: {"ABIERTA": "Abierta", "EN_REVISION": "En Revisión", "RESUELTA": "Resuelta"}[s],
                                key=f"est_inc_{iid}",
                            )

                            if rol_act == "SUPERVISOR":
                                btn_lbl_ack = "✅ Confirmar Recibido (Supervisor)" if not sup_rec else "💾 Actualizar nota/estado"
                                if ca3.button(btn_lbl_ack, key=f"btn_ack_sup_{iid}", type="primary", use_container_width=True):
                                    ok_a, msg_a = confirmar_recepcion_incidencia(iid, usuario_actual, "SUPERVISOR", nota_resp, est_nuevo)
                                    if ok_a:
                                        st.success(msg_a)
                                        st.rerun()
                            elif rol_act == "ADMIN_INTERNO":
                                btn_lbl_ack = "✅ Confirmar Recibido (Admin Int.)" if not adm_rec else "💾 Actualizar nota/estado"
                                if ca3.button(btn_lbl_ack, key=f"btn_ack_adm_{iid}", type="primary", use_container_width=True):
                                    ok_a, msg_a = confirmar_recepcion_incidencia(iid, usuario_actual, "ADMIN_INTERNO", nota_resp, est_nuevo)
                                    if ok_a:
                                        st.success(msg_a)
                                        st.rerun()
                            else:
                                if ca3.button(
                                    "✅ Confirmar Recibido (Admin)" if not adm_rec else "💾 Actualizar estado",
                                    key=f"btn_ack_admin_{iid}",
                                    type="primary",
                                    use_container_width=True,
                                ):
                                    ok_a, msg_a = confirmar_recepcion_incidencia(iid, usuario_actual, "ADMIN_INTERNO", nota_resp, est_nuevo)
                                    if ok_a:
                                        st.success(msg_a)
                                        st.rerun()
                                c_ex1, c_ex2 = st.columns([1.4, 0.8])
                                if not sup_rec:
                                    if c_ex1.button("🛡️ Marcar también Recibido por Supervisión", key=f"btn_ack_sup_by_adm_{iid}", use_container_width=True):
                                        confirmar_recepcion_incidencia(iid, usuario_actual, "SUPERVISOR", nota_resp, est_nuevo)
                                        st.rerun()
                                if c_ex2.button("🗑️ Eliminar", key=f"btn_del_inc_{iid}", use_container_width=True):
                                    eliminar_incidencia_puesto(iid)
                                    st.success("Incidencia eliminada.")
                                    st.rerun()
                            if permisos.get("control_disciplinario", False):
                                if st.button("⚖️ Escalar a Incidencia / Disciplina Laboral", key=f"btn_esc_disc_{iid}", use_container_width=True):
                                    st.session_state["disc_prefill"] = {
                                        "empleado_id": int(ir["empleado_id"]),
                                        "puesto_id": int(ir["puesto_id"]),
                                        "descripcion": f"[Escalado desde Novedad de Puesto #{iid}: {ir['titulo']}] {ir['descripcion']}",
                                    }
                                    st.session_state["modulo_key"] = "control_disciplinario"
                                    st.session_state["disc_subvista"] = "registrar"
                                    st.rerun()


        with tab_inc_traza:
            traza_res = calcular_metricas_trazabilidad_incidencias(df_inc_adm)
            df_tz = traza_res["df"]

            def _fmt_horas_resp(h_val):
                if h_val is None or pd.isna(h_val):
                    return "Sin datos"
                if h_val < 1.0:
                    return f"{int(round(h_val * 60))} min"
                return f"{h_val:.1f} h"

            kt1, kt2, kt3, kt4 = st.columns(4)
            kt1.metric("Acuse Supervisión", f"{traza_res['pct_sup']:.0f} %", f"Prom: {_fmt_horas_resp(traza_res['horas_sup_prom'])}")
            kt2.metric("Acuse Admin Interno", f"{traza_res['pct_adm']:.0f} %", f"Prom: {_fmt_horas_resp(traza_res['horas_adm_prom'])}")
            kt3.metric("⏱️ Tiempo Medio de Cierre", _fmt_horas_resp(traza_res["horas_cierre_prom"]))
            kt4.metric("Incidencias Resueltas", f"{int((df_tz['estado'] == 'RESUELTA').sum())} / {len(df_tz)}")

            # Gráfica 1 + Tiempos medios de respuesta
            c_tz1, c_tz2 = st.columns([1.45, 1.0], gap="large")

            with c_tz1:
                orden_etapas = ["🔴 Sin confirmar", "🟡 Parcial (1 rol)", "🟢 Confirmada (Ambos)", "✅ Resuelta"]
                colores_etapas = {
                    "🔴 Sin confirmar": "#ef4444",
                    "🟡 Parcial (1 rol)": "#f59e0b",
                    "🟢 Confirmada (Ambos)": "#0ea5e9",
                    "✅ Resuelta": "#10b981",
                }
                df_loc_traza = (
                    df_tz.groupby(["localidad", "etapa_traza"], as_index=False)
                    .size()
                    .rename(columns={"size": "cantidad"})
                )
                locs_ord = sorted(df_loc_traza["localidad"].unique().tolist())
                fig_traza_loc = go.Figure()
                for etapa_lbl in orden_etapas:
                    sub_et = df_loc_traza[df_loc_traza["etapa_traza"] == etapa_lbl]
                    if sub_et.empty:
                        continue
                    cant_map = dict(zip(sub_et["localidad"], sub_et["cantidad"]))
                    y_vals = [int(cant_map.get(lc, 0)) for lc in locs_ord]
                    fig_traza_loc.add_trace(
                        go.Bar(
                            name=etapa_lbl,
                            x=locs_ord,
                            y=y_vals,
                            text=[str(v) if v > 0 else "" for v in y_vals],
                            textposition="inside",
                            textfont=dict(color="#ffffff", size=12),
                            marker=dict(color=colores_etapas[etapa_lbl]),
                            hovertemplate=f"<b>%{{x}}</b><br>{etapa_lbl}: <b>%{{y}}</b> incidencia(s)<extra></extra>",
                        )
                    )
                estilizar_grafica_personal(
                    fig_traza_loc,
                    titulo="Trazabilidad de Confirmación y Cierre por Localidad",
                    titulo_x="Localidad",
                    titulo_y="Cantidad de incidencias",
                    n_categorias=len(locs_ord),
                    con_barras=True,
                )
                fig_traza_loc.update_layout(barmode="stack")
                st.plotly_chart(fig_traza_loc, use_container_width=True)

            with c_tz2:
                tiempos_rows = [
                    ("Acuse Supervisor", traza_res["horas_sup_prom"], "#0062b8"),
                    ("Acuse Admin Interno", traza_res["horas_adm_prom"], "#f59e0b"),
                    ("Cierre Total (Resuelta)", traza_res["horas_cierre_prom"], "#10b981"),
                ]
                tiempos_con_dato = [t for t in tiempos_rows if t[1] is not None]
                if not tiempos_con_dato:
                    st.info(
                        "Aún no hay acuses o cierres registrados para calcular tiempos medios de respuesta. "
                        "Cuando Supervisión o Administración confirmen una incidencia, aparecerá aquí el indicador."
                    )
                else:
                    fig_sla = go.Figure()
                    x_sla = [t[0] for t in tiempos_con_dato]
                    y_sla = [t[1] for t in tiempos_con_dato]
                    c_sla = [t[2] for t in tiempos_con_dato]
                    fig_sla.add_trace(
                        go.Bar(
                            x=x_sla,
                            y=y_sla,
                            text=[f"<b>{_fmt_horas_resp(v)}</b>" for v in y_sla],
                            textposition="outside",
                            textfont=dict(color="#0f172a", size=13),
                            marker=dict(color=c_sla),
                            hovertemplate="<b>%{x}</b><br>Tiempo promedio: <b>%{y:.2f} h</b><extra></extra>",
                            showlegend=False,
                        )
                    )
                    max_sla = max(0.5, max(y_sla) * 1.28)
                    estilizar_grafica_personal(
                        fig_sla,
                        titulo="Tiempos Medios de Respuesta y Cierre (h)",
                        titulo_x="Hito de trazabilidad",
                        titulo_y="Horas promedio (h)",
                        n_categorias=len(x_sla),
                        con_barras=True,
                    )
                    fig_sla.update_layout(yaxis_range=[0, max_sla])
                    st.plotly_chart(fig_sla, use_container_width=True)

            # Gráfica 2: Mapa de Calor (Garita / Puesto x Categoría)
            st.subheader("🔥 Focos Repetitivos: Garita / Puesto × Categoría de Incidencia")
            df_tz["puesto_etq"] = "[" + df_tz["localidad"] + "] " + df_tz["puesto_nombre"]
            matriz_hm = pd.crosstab(df_tz["puesto_etq"], df_tz["categoria"])
            if not matriz_hm.empty:
                z_vals = matriz_hm.values
                fig_hm = go.Figure(
                    data=go.Heatmap(
                        z=z_vals,
                        x=matriz_hm.columns.tolist(),
                        y=matriz_hm.index.tolist(),
                        text=z_vals,
                        texttemplate="<b>%{text}</b>",
                        textfont=dict(size=13, color="#0f172a"),
                        colorscale=[[0.0, "#f8fafc"], [0.01, "#dbeafe"], [0.5, "#60a5fa"], [1.0, "#1d4ed8"]],
                        showscale=True,
                        colorbar=dict(title="Incidencias", tickfont=dict(color="#0f172a")),
                        hovertemplate="<b>%{y}</b><br>Categoría: %{x}<br>Incidencias: <b>%{z}</b><extra></extra>",
                    )
                )
                fig_hm.update_layout(
                    title=dict(
                        text="<b>Mapa de Calor: Incidencias por Garita y Tipo</b>",
                        x=0.5,
                        xanchor="center",
                        font=dict(color="#0f172a", size=16),
                    ),
                    plot_bgcolor="#ffffff",
                    paper_bgcolor="#ffffff",
                    xaxis=dict(title="<b>Categoría de Incidencia</b>", tickfont=dict(color="#0f172a", size=12), tickangle=-15),
                    yaxis=dict(title="<b>Puesto / Garita</b>", tickfont=dict(color="#0f172a", size=12), autorange="reversed"),
                    height=max(310, 120 + 58 * len(matriz_hm.index)),
                    margin=dict(l=40, r=30, t=70, b=80),
                )
                st.plotly_chart(fig_hm, use_container_width=True)

            # Tabla de auditoría de tiempos de respuesta por incidencia
            with st.expander("📑 Tabla de auditoría de tiempos de respuesta por incidencia", expanded=False):
                t_aud = df_tz.copy()
                t_aud["Reportada"] = t_aud["fecha_reporte"].apply(formatear_fecha_hora_legible)
                t_aud["Acuse Sup."] = t_aud["horas_acuse_sup"].apply(lambda v: _fmt_horas_resp(v) if pd.notna(v) else "Pendiente")
                t_aud["Acuse Admin"] = t_aud["horas_acuse_adm"].apply(lambda v: _fmt_horas_resp(v) if pd.notna(v) else "Pendiente")
                t_aud["Tiempo Cierre"] = t_aud["horas_cierre"].apply(lambda v: _fmt_horas_resp(v) if pd.notna(v) else "Abierta")
                st.dataframe(
                    t_aud[
                        ["id", "Reportada", "localidad", "puesto_nombre", "nombre_empleado", "categoria", "gravedad", "etapa_traza", "Acuse Sup.", "Acuse Admin", "Tiempo Cierre"]
                    ].rename(
                        columns={
                            "id": "ID",
                            "localidad": "Localidad",
                            "puesto_nombre": "Garita / Puesto",
                            "nombre_empleado": "Vigilante",
                            "categoria": "Categoría",
                            "gravedad": "Gravedad",
                            "etapa_traza": "Trazabilidad",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )


elif modulo_key == "disponibilidad_permisos":
    st.title("📅 Permisos, Ausencias y Disponibilidad de Personal")
    st.caption(
        "Consulta con qué vigilantes cuentas en cualquier rango de fechas, aprueba o rechaza solicitudes de permisos "
        "y registra vacaciones, licencias médicas o permisos directamente."
    )

    df_pa = cargar_permisos_ausencias()
    pend_pa_df = df_pa[df_pa["estado"] == "PENDIENTE"].copy() if not df_pa.empty else pd.DataFrame()

    tab_disp, tab_sol_pend, tab_reg_aus, tab_hist_pa, tab_traza_pa = st.tabs([
        "👥 Disponibilidad por Fechas",
        f"📥 Solicitudes Pendientes ({len(pend_pa_df)})",
        "➕ Registrar Vacaciones / Permiso / Licencia",
        "🗂️ Historial Completo",
        "📊 Trazabilidad y Cobertura",
    ])

    # ------------------------------------------------------------------
    # TAB 1: CONSULTAR CON QUÉ VIGILANTES CUENTO EN UN RANGO DE FECHAS
    # ------------------------------------------------------------------
    with tab_disp:
        with st.container(border=True):
            st.markdown("**Selecciona el rango de fechas para verificar con qué vigilantes cuentas:**")
            cd1, cd2, cd3 = st.columns([1.0, 1.0, 1.2])
            d_desde = cd1.date_input("📅 Desde", value=date.today(), key="disp_desde")
            d_hasta = cd2.date_input("📅 Hasta", value=date.today() + timedelta(days=7), min_value=d_desde, key="disp_hasta")
            q_disp = cd3.text_input("🔍 Buscar vigilante", placeholder="Nombre o código...", key="disp_busq")

        emp_base_disp = empleados_df.copy()
        if q_disp.strip():
            qd = q_disp.strip().lower()
            emp_base_disp = emp_base_disp[
                emp_base_disp["nombre"].str.lower().str.contains(qd, na=False)
                | emp_base_disp["codigo"].str.lower().str.contains(qd, na=False)
            ]

        disponibles_df, ausentes_df, solap_df = calcular_disponibilidad_rango(emp_base_disp, df_pa, d_desde, d_hasta)
        tot_emp_d = len(emp_base_disp)
        n_disp = len(disponibles_df)
        n_aus = len(ausentes_df)
        pct_disp = round((n_disp / tot_emp_d) * 100.0, 1) if tot_emp_d > 0 else 0.0

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Plantilla Evaluada", tot_emp_d)
        m2.metric("✅ Vigilantes Disponibles", n_disp, f"{pct_disp:.0f}% operativos")
        m3.metric("🏖️ En Permiso / Vacaciones / Licencia", n_aus)
        m4.metric("⏳ Solicitudes Pendientes", len(pend_pa_df))

        col_d_ok, col_d_no = st.columns(2, gap="large")
        with col_d_ok:
            st.subheader(f"✅ Vigilantes Disponibles ({n_disp})")
            st.caption(f"Personal disponible del {d_desde.strftime('%d/%m/%Y')} al {d_hasta.strftime('%d/%m/%Y')}")
            if disponibles_df.empty:
                st.warning("No hay vigilantes disponibles en este rango de fechas.")
            else:
                st.dataframe(
                    disponibles_df[["codigo", "nombre", "telefono", "uid_rfid"]].rename(
                        columns={
                            "codigo": "Código",
                            "nombre": "Vigilante",
                            "telefono": "Teléfono",
                            "uid_rfid": "Token RFID",
                        }
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

        with col_d_no:
            st.subheader(f"🏖️ Ausentes / Con Permiso ({n_aus})")
            st.caption(f"Con vacaciones, permiso o licencia activa en este rango")
            if ausentes_df.empty:
                st.success("Toda la plantilla evaluada está disponible en este rango de fechas.")
            else:
                st.dataframe(
                    ausentes_df[["Código", "Vigilante", "Motivo / Estado", "Período de Ausencia", "Teléfono"]],
                    use_container_width=True,
                    hide_index=True,
                )

        # Cronograma visual de ausencias en el rango si existen
        if not solap_df.empty:
            st.subheader("🗓️ Cronograma de Ausencias en el Período")
            gantt_df = solap_df.copy()
            gantt_df["Inicio"] = pd.to_datetime(gantt_df["fecha_inicio"])
            # Sumar 1 día al fin para que el día final se dibuje completo en el timeline
            gantt_df["Fin"] = pd.to_datetime(gantt_df["fecha_fin"]) + pd.Timedelta(days=1)
            gantt_df["Empleado"] = gantt_df["codigo_empleado"] + " — " + gantt_df["nombre_empleado"]
            fig_tl = px.timeline(
                gantt_df,
                x_start="Inicio",
                x_end="Fin",
                y="Empleado",
                color="tipo_permiso",
                hover_data={"motivo": True, "dias_totales": True, "Inicio": "|%d/%m/%Y", "Fin": False},
                title="Ausencias Aprobadas (Vacaciones, Permisos y Licencias)",
                labels={"tipo_permiso": "Motivo", "dias_totales": "Días", "motivo": "Detalle"},
            )
            fig_tl.update_yaxes(autorange="reversed")
            fig_tl.update_layout(plot_bgcolor="#ffffff", paper_bgcolor="#ffffff")
            st.plotly_chart(fig_tl, use_container_width=True)

    # ------------------------------------------------------------------
    # TAB 2: APROBAR O RECHAZAR SOLICITUDES ENVIADAS POR VIGILANTES
    # ------------------------------------------------------------------
    with tab_sol_pend:
        if pend_pa_df.empty:
            st.success("No hay solicitudes de permisos pendientes de revisión.")
        else:
            st.caption("Al aprobar una solicitud, el vigilante pasará automáticamente a figurar como ausente en ese rango de fechas.")
            sp_f1, sp_f2, sp_f3 = st.columns([1.1, 1.1, 1.2])
            sp_vig_f = sp_f1.selectbox("Vigilante", ["Todos"] + sorted(pend_pa_df["nombre_empleado"].dropna().unique().tolist()), key="sp_pend_vig")
            sp_tipo_f = sp_f2.selectbox("Tipo de permiso", ["Todos"] + sorted(pend_pa_df["tipo_permiso"].dropna().unique().tolist()), key="sp_pend_tipo")
            sp_q_f = sp_f3.text_input("🔍 Buscar", placeholder="Motivo o vigilante...", key="sp_pend_q")

            pend_fil = pend_pa_df.copy()
            if sp_vig_f != "Todos":
                pend_fil = pend_fil[pend_fil["nombre_empleado"] == sp_vig_f]
            if sp_tipo_f != "Todos":
                pend_fil = pend_fil[pend_fil["tipo_permiso"] == sp_tipo_f]
            if sp_q_f.strip():
                qsp = sp_q_f.strip().lower()
                pend_fil = pend_fil[
                    pend_fil["nombre_empleado"].str.lower().str.contains(qsp, na=False)
                    | pend_fil["tipo_permiso"].str.lower().str.contains(qsp, na=False)
                    | pend_fil["motivo"].fillna("").str.lower().str.contains(qsp, na=False)
                ]

            tsp1, tsp2 = st.columns([1.4, 1.2], vertical_alignment="center")
            mostrar_sp_pend = tsp1.toggle(f"👁️ Mostrar solicitudes ({len(pend_fil)})", value=True, key="tog_show_sp_pend")
            expandir_sp_pend = tsp2.toggle("📂 Expandir todas", value=(len(pend_fil) <= 3), key="tog_exp_sp_pend")

            if mostrar_sp_pend:
                if pend_fil.empty:
                    st.info("No hay solicitudes pendientes que coincidan con el filtro.")
                else:
                    pend_pag = paginar_df_ui(pend_fil, "sol_pend", opciones=(5, 10, 20), default_idx=0)
                    for _, sr in pend_pag.iterrows():
                        sid = int(sr["id"])
                        fi_txt = pd.to_datetime(sr["fecha_inicio"]).strftime("%d/%m/%Y")
                        ff_txt = pd.to_datetime(sr["fecha_fin"]).strftime("%d/%m/%Y")
                        resumen_sol = (
                            f"⏳ **{sr['codigo_empleado']} — {sr['nombre_empleado']}** · "
                            f"📌 {sr['tipo_permiso']} · 📅 {fi_txt} al {ff_txt} ({int(sr['dias_totales'])} d)"
                        )
                        with st.expander(resumen_sol, expanded=expandir_sp_pend):
                            st.caption(
                                f"Solicitado el {formatear_fecha_hora_legible(sr['fecha_solicitud'])} · "
                                f"Motivo: {sr['motivo']}"
                            )
                            rc1, rc2, rc3 = st.columns([2.2, 0.9, 0.9], vertical_alignment="bottom")
                            nota_rev = rc1.text_input(
                                "Comentario de respuesta (opcional)",
                                placeholder="Ej. Aprobado, se coordinó relevo con otro vigilante.",
                                key=f"nota_rev_pa_{sid}",
                            )
                            if rc2.button("✅ Aprobar", key=f"btn_apr_pa_{sid}", type="primary", use_container_width=True):
                                ok_r, msg_r = resolver_solicitud_permiso(sid, "APROBADO", nota_rev, usuario_actual)
                                if ok_r:
                                    st.success(msg_r)
                                    st.rerun()
                            if rc3.button("❌ Rechazar", key=f"btn_rej_pa_{sid}", use_container_width=True):
                                ok_r, msg_r = resolver_solicitud_permiso(sid, "RECHAZADO", nota_rev, usuario_actual)
                                if ok_r:
                                    st.warning(msg_r)
                                    st.rerun()

    # ------------------------------------------------------------------
    # TAB 3: COLOCAR DIRECTAMENTE A UN EMPLEADO EN VACACIONES / PERMISO / LICENCIA
    # ------------------------------------------------------------------
    with tab_reg_aus:
        st.subheader("Registrar Vacaciones, Permiso o Licencia a un Vigilante")
        with st.container(border=True):
            _mostrar_aviso_form("form_ausencia_directa")
            _r_form_ausencia_directa = _form_rev("form_ausencia_directa")
            with st.form(f"form_ausencia_directa_{_r_form_ausencia_directa}"):
                ad1, ad2 = st.columns(2)
                ad_emp_id = ad1.selectbox(
                    "Vigilante *",
                    empleados_df["id"].tolist(),
                    format_func=lambda x: (
                        f"{empleados_df.loc[empleados_df['id'] == x, 'codigo'].values[0]} — "
                        f"{empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}"
                    ),
                )
                ad_tipo = ad2.selectbox("Situación / Tipo *", TIPOS_PERMISO_AUSENCIA)

                ad3, ad4 = st.columns(2)
                ad_desde = ad3.date_input("📅 Fecha de inicio *", value=date.today())
                ad_hasta = ad4.date_input("📅 Fecha de fin *", value=date.today() + timedelta(days=3))

                ad_motivo = st.text_area(
                    "Observaciones / Justificante",
                    placeholder="Ej. Vacaciones anuales aprobadas, licencia médica con parte adjunto...",
                    height=100,
                )

                if st.form_submit_button("💾 Guardar en Planificación de Ausencias", type="primary", use_container_width=True):
                    ok_ad, msg_ad = registrar_ausencia_directa(
                        empleado_id=ad_emp_id,
                        tipo_permiso=ad_tipo,
                        fecha_inicio=ad_desde,
                        fecha_fin=ad_hasta,
                        motivo=ad_motivo,
                        usuario_actor=usuario_actual,
                    )
                    if ok_ad:
                        _reset_form_y_avisar("form_ausencia_directa", msg_ad)
                        st.rerun()
                    else:
                        st.error(msg_ad)

    # ------------------------------------------------------------------
    # TAB 4: HISTORIAL COMPLETO Y ELIMINACIÓN / GESTIÓN
    # ------------------------------------------------------------------
    with tab_hist_pa:
        if df_pa.empty:
            st.info("Aún no hay permisos ni ausencias registradas.")
        else:
            fh1, fh2, fh3, fh4, fh5 = st.columns([1.05, 1.0, 1.05, 0.9, 1.15])
            f_per_pa = fh1.selectbox("Período", OPCIONES_PERIODO_PERMISOS, index=0, key="fh_per_pa")
            f_emp_pa = fh2.selectbox("Vigilante", ["Todos"] + sorted(df_pa["nombre_empleado"].dropna().unique().tolist()), key="fh_emp_pa")
            f_tipo_pa = fh3.selectbox("Tipo", ["Todos"] + sorted(df_pa["tipo_permiso"].dropna().unique().tolist()), key="fh_tipo_pa")
            f_est_pa = fh4.selectbox("Estado", ["Todos", "APROBADO", "PENDIENTE", "RECHAZADO", "CANCELADO"], key="fh_est_pa")
            f_q_pa = fh5.text_input("🔍 Buscar", placeholder="Motivo o nota...", key="fh_q_pa")

            hp_d1 = hp_d2 = None
            if f_per_pa == "Rango personalizado":
                chp1, chp2 = st.columns(2)
                hp_d1 = chp1.date_input("Desde", value=date.today() - timedelta(days=30), key="hp_d1")
                hp_d2 = chp2.date_input("Hasta", value=date.today() + timedelta(days=30), min_value=hp_d1, key="hp_d2")

            df_pa_v = aplicar_filtro_periodo(df_pa, "fecha_inicio", f_per_pa, hp_d1, hp_d2, col_fecha_fin="fecha_fin")
            if f_emp_pa != "Todos":
                df_pa_v = df_pa_v[df_pa_v["nombre_empleado"] == f_emp_pa]
            if f_tipo_pa != "Todos":
                df_pa_v = df_pa_v[df_pa_v["tipo_permiso"] == f_tipo_pa]
            if f_est_pa != "Todos":
                df_pa_v = df_pa_v[df_pa_v["estado"] == f_est_pa]
            if f_q_pa.strip():
                qhp = f_q_pa.strip().lower()
                df_pa_v = df_pa_v[
                    df_pa_v["nombre_empleado"].str.lower().str.contains(qhp, na=False)
                    | df_pa_v["tipo_permiso"].str.lower().str.contains(qhp, na=False)
                    | df_pa_v["motivo"].fillna("").str.lower().str.contains(qhp, na=False)
                    | df_pa_v["comentario_revision"].fillna("").str.lower().str.contains(qhp, na=False)
                ]

            mostrar_hp = st.toggle(
                f"👁️ Mostrar historial de permisos ({len(df_pa_v)} de {len(df_pa)})",
                value=True,
                key="tog_show_hp",
            )
            if mostrar_hp:
                if df_pa_v.empty:
                    st.info("No hay registros que coincidan con el filtro.")
                else:
                    df_pa_pag = paginar_df_ui(df_pa_v, "hist_pa", opciones=(10, 20, 50), default_idx=0)
                    t_pa = df_pa_pag.copy()
                    t_pa["Vigilante"] = t_pa["codigo_empleado"] + " — " + t_pa["nombre_empleado"]
                    t_pa["Desde"] = pd.to_datetime(t_pa["fecha_inicio"]).dt.strftime("%d/%m/%Y")
                    t_pa["Hasta"] = pd.to_datetime(t_pa["fecha_fin"]).dt.strftime("%d/%m/%Y")
                    t_pa["Estado"] = t_pa["estado"].map(
                        {"PENDIENTE": "⏳ Pendiente", "APROBADO": "✅ Aprobado", "RECHAZADO": "❌ Rechazado", "CANCELADO": "⚪ Cancelado"}
                    ).fillna(t_pa["estado"])
                    t_pa["Origen"] = t_pa["origen"].map(
                        {"SOLICITUD_VIGILANTE": "Solicitud vigilante", "ASIGNACION_DIRECTA": "Registro directo"}
                    ).fillna(t_pa["origen"])
                    t_pa["Gestionado por"] = t_pa.apply(
                        lambda r: f"{r['revisado_por_nombre']} ({r['revisado_por_rol']})" if pd.notna(r.get("revisado_por_nombre")) else "—",
                        axis=1,
                    )

                    st.dataframe(
                        t_pa[
                            ["id", "Vigilante", "tipo_permiso", "Desde", "Hasta", "dias_totales", "Estado", "Origen", "motivo", "Gestionado por", "comentario_revision"]
                        ].rename(
                            columns={
                                "id": "ID",
                                "tipo_permiso": "Tipo",
                                "dias_totales": "Días",
                                "motivo": "Motivo",
                                "comentario_revision": "Nota Revisión",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )

                    del_c1, del_c2 = st.columns([2.4, 1.0], vertical_alignment="bottom")
                    pa_del_id = del_c1.selectbox(
                        "Eliminar un registro de permiso/ausencia",
                        df_pa_v["id"].tolist(),
                        format_func=lambda pid: next(
                            f"#{pid} — {r['nombre_empleado']} · {r['tipo_permiso']} ({r['fecha_inicio']} al {r['fecha_fin']})"
                            for _, r in df_pa_v.iterrows()
                            if int(r["id"]) == pid
                        ),
                        key="sel_del_pa",
                    )
                    if del_c2.button("🗑️ Eliminar registro", key="btn_del_pa", use_container_width=True):
                        eliminar_permiso_ausencia(int(pa_del_id))
                        st.success("Registro eliminado correctamente.")
                        st.rerun()


    # ------------------------------------------------------------------
    # TAB 5: TRAZABILIDAD Y ANALÍTICA DE COBERTURA Y AUSENTISMO
    # ------------------------------------------------------------------
    with tab_traza_pa:
        st.subheader("Cobertura Diaria de Plantilla y Trazabilidad de Ausencias")
        with st.container(border=True):
            ct1, ct2, ct3 = st.columns([1.0, 1.0, 1.1])
            tr_desde = ct1.date_input("📅 Desde", value=date.today(), key="traza_pa_desde")
            tr_hasta = ct2.date_input("📅 Hasta", value=date.today() + timedelta(days=14), min_value=tr_desde, key="traza_pa_hasta")
            min_def = min(max(1, len(puestos_df)), max(1, len(empleados_df)))
            min_op_req = ct3.number_input(
                "🛡️ Mínimo operativo requerido (vigilantes/día)",
                min_value=1,
                max_value=max(1, len(empleados_df) + 10),
                value=int(min_def),
                step=1,
                key="traza_pa_min_op",
                help="Referencia de vigilantes mínimos necesarios por día para cubrir los puestos activos.",
            )

        df_cov = calcular_cobertura_diaria(empleados_df, df_pa, tr_desde, tr_hasta)
        dias_deficit = int((df_cov["disponibles"] < min_op_req).sum()) if not df_cov.empty else 0
        min_disp_rango = int(df_cov["disponibles"].min()) if not df_cov.empty else 0

        aprob_pa = df_pa[df_pa["estado"] == "APROBADO"].copy() if not df_pa.empty else pd.DataFrame()
        dias_aprob_tot = int(aprob_pa["dias_totales"].sum()) if not aprob_pa.empty else 0

        # Tiempo promedio de resolución de solicitudes enviadas por vigilantes
        t_rev_txt = "Sin datos"
        if not df_pa.empty:
            sol_rev = df_pa[
                (df_pa["origen"] == "SOLICITUD_VIGILANTE")
                & (df_pa["estado"].isin(["APROBADO", "RECHAZADO"]))
                & (df_pa["fecha_revision"].notna())
            ].copy()
            if not sol_rev.empty:
                diff_h = (
                    (pd.to_datetime(sol_rev["fecha_revision"], errors="coerce")
                     - pd.to_datetime(sol_rev["fecha_solicitud"], errors="coerce"))
                    .dt.total_seconds() / 3600.0
                ).clip(lower=0.0).dropna()
                if not diff_h.empty:
                    prom_h = float(diff_h.mean())
                    t_rev_txt = f"{int(round(prom_h * 60))} min" if prom_h < 1.0 else f"{prom_h:.1f} h"

        kp1, kp2, kp3, kp4 = st.columns(4)
        kp1.metric("Días Bajo Mínimo Operativo", dias_deficit, delta="Alerta cobertura" if dias_deficit > 0 else "Cobertura OK", delta_color="inverse" if dias_deficit > 0 else "normal")
        kp2.metric("Mínimo Disponible en Rango", f"{min_disp_rango} / {len(empleados_df)}")
        kp3.metric("Días Aprobados (Histórico)", f"{dias_aprob_tot} días")
        kp4.metric("⏱️ Respuesta a Solicitudes", t_rev_txt)

        if dias_deficit > 0:
            fechas_alerta = ", ".join(df_cov[df_cov["disponibles"] < min_op_req]["fecha_completa"].tolist()[:6])
            st.warning(
                f"⚠️ Hay **{dias_deficit} día(s)** por debajo del mínimo operativo de **{min_op_req}** vigilante(s): {fechas_alerta}."
            )

        # Gráfica 3: Curva Diaria de Cobertura vs. Mínimo Operativo
        if not df_cov.empty:
            colores_dias = ["#dc2626" if d < min_op_req else "#0062b8" for d in df_cov["disponibles"]]
            fig_cov = go.Figure()
            fig_cov.add_trace(
                go.Scatter(
                    name="Vigilantes disponibles",
                    x=df_cov["fecha_lbl"],
                    y=df_cov["disponibles"],
                    mode="lines+markers+text",
                    fill="tozeroy",
                    fillcolor="rgba(0, 119, 194, 0.12)",
                    line=dict(color="#0062b8", width=3),
                    marker=dict(size=10, color=colores_dias, line=dict(color="#ffffff", width=1.8)),
                    text=[f"<b>{v}</b>" for v in df_cov["disponibles"]],
                    textposition="top center",
                    textfont=dict(color="#0f172a", size=12),
                    customdata=df_cov[["fecha_completa", "ausentes", "detalle_ausentes"]].values,
                    hovertemplate=(
                        "<b>%{customdata[0]}</b><br>"
                        "Disponibles: <b>%{y}</b> · Ausentes: <b>%{customdata[1]}</b><br>"
                        "Detalle: %{customdata[2]}<extra></extra>"
                    ),
                )
            )
            fig_cov.add_trace(
                go.Scatter(
                    name=f"Mínimo operativo ({min_op_req} vig.)",
                    x=df_cov["fecha_lbl"],
                    y=[min_op_req] * len(df_cov),
                    mode="lines",
                    line=dict(color="#dc2626", width=2.2, dash="dash"),
                    hoverinfo="skip",
                )
            )
            max_y_cov = max(len(empleados_df), min_op_req) + 1.5
            estilizar_grafica_personal(
                fig_cov,
                titulo=f"Cobertura Diaria Disponible vs. Mínimo Operativo ({tr_desde.strftime('%d/%m/%Y')} – {tr_hasta.strftime('%d/%m/%Y')})",
                titulo_x="Fecha",
                titulo_y="Vigilantes disponibles",
                n_categorias=len(df_cov),
                con_barras=False,
            )
            fig_cov.update_layout(yaxis_range=[0, max_y_cov])
            st.plotly_chart(fig_cov, use_container_width=True)

        # Gráfica 4: Distribución de Días de Ausencia por Motivo + por Vigilante
        st.subheader("📊 Distribución de Ausencias Aprobadas por Motivo y Vigilante")
        if aprob_pa.empty:
            st.info(
                "Aún no hay permisos, vacaciones o licencias aprobadas para graficar. "
                "En cuanto apruebes una solicitud o registres una ausencia, verás aquí el desglose."
            )
        else:
            cg_p1, cg_p2 = st.columns(2, gap="large")
            with cg_p1:
                por_motivo = (
                    aprob_pa.groupby("tipo_permiso", as_index=False)
                    .agg(dias=("dias_totales", "sum"), registros=("id", "count"))
                    .sort_values("dias", ascending=True)
                )
                fig_mot = go.Figure(
                    go.Bar(
                        x=por_motivo["dias"],
                        y=por_motivo["tipo_permiso"],
                        orientation="h",
                        text=[f"<b>{d} d</b> ({r} reg.)" for d, r in zip(por_motivo["dias"], por_motivo["registros"])],
                        textposition="outside",
                        textfont=dict(color="#0f172a", size=12),
                        marker=dict(color="#0077c2"),
                        customdata=por_motivo[["registros"]].values,
                        hovertemplate="<b>%{y}</b><br>Total días aprobados: <b>%{x}</b><br>Registros: %{customdata[0]}<extra></extra>",
                        showlegend=False,
                    )
                )
                max_dm = max(2, int(por_motivo["dias"].max()) * 1.32)
                fig_mot.update_layout(
                    title=dict(text="<b>Días Aprobados por Tipo de Permiso / Ausencia</b>", x=0.5, xanchor="center", font=dict(color="#0f172a", size=15)),
                    plot_bgcolor="#ffffff",
                    paper_bgcolor="#ffffff",
                    xaxis=dict(title="<b>Días totales</b>", range=[0, max_dm], tickfont=dict(color="#0f172a", size=12), gridcolor="#e2e8f0"),
                    yaxis=dict(title="", tickfont=dict(color="#0f172a", size=12)),
                    margin=dict(l=20, r=40, t=60, b=50),
                )
                st.plotly_chart(fig_mot, use_container_width=True)

            with cg_p2:
                por_emp_pa = (
                    aprob_pa.groupby(["nombre_empleado", "tipo_permiso"], as_index=False)["dias_totales"]
                    .sum()
                )
                fig_emp_pa = px.bar(
                    por_emp_pa,
                    x="nombre_empleado",
                    y="dias_totales",
                    color="tipo_permiso",
                    barmode="stack",
                    text_auto=True,
                    title="Días de Ausencia Aprobados por Vigilante",
                    labels={"nombre_empleado": "Vigilante", "dias_totales": "Días", "tipo_permiso": "Motivo"},
                )
                estilizar_grafica_personal(
                    fig_emp_pa,
                    titulo="Días de Ausencia Aprobados por Vigilante",
                    titulo_x="Vigilante",
                    titulo_y="Días acumulados",
                    n_categorias=por_emp_pa["nombre_empleado"].nunique(),
                    con_barras=True,
                )
                st.plotly_chart(fig_emp_pa, use_container_width=True)


elif modulo_key == "hardware_rfid":
    st.title("📡 Máquinas RFID (Wi-Fi / 4G / Offline)")
    col_sim, col_doc = st.columns(2, gap="large")
    with col_sim:
        st.subheader("Simulador de máquina en garita")
        rfid_emp_id = st.selectbox("Tarjeta / Token RFID", empleados_df["id"].tolist(), format_func=lambda x: f"{empleados_df.loc[empleados_df['id'] == x, 'uid_rfid'].values[0]} — {empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}")
        rfid_puesto_id = st.selectbox("Garita / Localidad", puestos_df["id"].tolist(), format_func=lambda x: f"[{puestos_df.loc[puestos_df['id'] == x, 'localidad'].values[0]}] {puestos_df.loc[puestos_df['id'] == x, 'nombre'].values[0]}")
        modo_red_sim = st.radio("Canal de transmisión del dispositivo", ["WIFI_CLIENTE", "4G_AUTONOMO", "OFFLINE_SYNC"], horizontal=True)
        disp_id = st.text_input("ID de máquina", value="GARITA-DUAL-01")
        if st.button("💳 Pasar tarjeta/token por lector", type="primary", use_container_width=True):
            uid = empleados_df.loc[empleados_df["id"] == rfid_emp_id, "uid_rfid"].values[0]
            qr_p = puestos_df.loc[puestos_df["id"] == rfid_puesto_id, "codigo_qr"].values[0]
            resultado = procesar_marcaje_hardware(uid_rfid=uid, dispositivo_id=disp_id, codigo_qr_puesto=qr_p, modo_red=modo_red_sim, jornada_estandar_h=jornada_std, factor_hora_extra=factor_extra, plus_nocturnidad=plus_noche, bot_token=telegram_token)
            st.success(f"Registrado ({resultado['accion']} vía {resultado['modo_red']}):")
            st.json(resultado)
    with col_doc:
        st.subheader("Endpoint FastAPI para máquinas físicas")
        st.code("uvicorn api_hardware:app --host 0.0.0.0 --port 8000 --reload", language="bash")
        st.code(
            """curl -X POST http://TU_SERVIDOR:8000/api/v1/hardware/marcaje \\
  -H "Content-Type: application/json" \\
  -H "X-API-Key: SEGURIDAD-DEMO-2026" \\
  -d '{
    "uid_rfid": "RFID-A1B2C301",
    "dispositivo_id": "GARITA-SEV-01",
    "codigo_qr_puesto": "QR-LOG-01",
    "modo_red": "4G_AUTONOMO"
  }'""",
            language="bash",
        )


elif modulo_key == "usuarios_permisos":
    st.title("🛠️ Administración del Portal")
    usuarios_lista = listar_usuarios()
    historial_lista = listar_historial_accesos(limite=100)
    supervisores_adm = [
        u for u in usuarios_lista
        if u["rol"] in ("SUPERVISOR", "ADMIN_INTERNO", "ADMIN") and int(u.get("activo") or 0) == 1
    ]

    tab_loc, tab_usr_hist, tab_perm, tab_cfg_gen = st.tabs([
        "📍 Localidades y Garitas",
        "👥 Usuarios y Accesos",
        "🎛️ Permisos por Sección",
        "⚙️ Configuración General",
    ])

    # --------------------------------------------------------------------------
    # 1. CATÁLOGO MAESTRO DE LOCALIDADES Y GARITAS / PUESTOS FÍSICOS
    # --------------------------------------------------------------------------
    with tab_loc:
        st.subheader("1. Localidades y Zonas Operativas")
        _mostrar_aviso_form("loc_acciones")
        if st.session_state.pop("_reset_crear_loc", False):
            st.session_state["nueva_loc_nom_in"] = ""
            st.session_state["nueva_loc_desc_in"] = ""

        with st.container(border=True):
            st.markdown("**➕ Crear Nueva Localidad / Zona**")
            cl1, cl2, cl3 = st.columns([1.2, 1.8, 0.9], vertical_alignment="bottom")
            nueva_loc_nom = cl1.text_input("Nombre de la Localidad *", placeholder="Ej. Santo Domingo, Santiago...", key="nueva_loc_nom_in")
            nueva_loc_desc = cl2.text_input("Descripción / Zona", placeholder="Ej. Zona metropolitana y parques industriales", key="nueva_loc_desc_in")
            if cl3.button("Crear Localidad", key="btn_crear_loc", type="primary", use_container_width=True):
                if not nueva_loc_nom.strip():
                    st.error("Escribe el nombre de la localidad.")
                else:
                    try:
                        conn = get_connection()
                        conn.execute(
                            "INSERT INTO localidades (nombre, descripcion) VALUES (?, ?)",
                            (nueva_loc_nom.strip(), nueva_loc_desc.strip()),
                        )
                        conn.commit()
                        conn.close()
                        st.session_state["_reset_crear_loc"] = True
                        _reset_form_y_avisar("loc_acciones", f"Localidad '{nueva_loc_nom.strip()}' creada.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"No se pudo crear la localidad: {exc}")

        locs_disp = sorted(set(puestos_df["localidad"].dropna().tolist()) | set(localidades_df["nombre"].dropna().tolist()))
        loc_desc_map = {r["nombre"]: (r["descripcion"] or "") for _, r in localidades_df.iterrows()}

        for l_nom in locs_disp:
            g_loc_total = puestos_df[puestos_df["localidad"].fillna("").str.strip().str.casefold() == str(l_nom).strip().casefold()]
            desc_loc = loc_desc_map.get(l_nom, "")
            exp_loc_open = (
                st.session_state.get("edit_loc_target") == l_nom
                or st.session_state.get("del_loc_target") == l_nom
            )
            with st.expander(f"📍 {l_nom} ({len(g_loc_total)} garita(s)/puesto(s))", expanded=exp_loc_open):
                lc1, lc2, lc3 = st.columns([3.4, 0.95, 0.95], vertical_alignment="center")
                lc1.caption(f"📝 {desc_loc}" if desc_loc else "Sin descripción registrada.")
                if lc2.button("✏️ Editar", key=f"btn_edit_loc_{l_nom}", use_container_width=True):
                    st.session_state["edit_loc_target"] = l_nom
                    st.session_state.pop("del_loc_target", None)
                    st.rerun()
                if lc3.button("🗑️ Borrar", key=f"btn_del_loc_{l_nom}", use_container_width=True):
                    st.session_state["del_loc_target"] = l_nom
                    st.session_state.pop("edit_loc_target", None)
                    st.rerun()

                if st.session_state.get("edit_loc_target") == l_nom:
                    with st.container(border=True):
                        with st.form(f"form_edit_loc_{l_nom}"):
                            el1, el2 = st.columns(2)
                            e_loc_nom = el1.text_input("Nuevo nombre *", value=l_nom)
                            e_loc_desc = el2.text_input("Descripción / Zona", value=desc_loc)
                            eb1, eb2 = st.columns(2)
                            if eb1.form_submit_button("💾 Guardar cambios", type="primary", use_container_width=True):
                                ok_el, msg_el = editar_localidad(l_nom, e_loc_nom, e_loc_desc)
                                if ok_el:
                                    st.session_state.pop("edit_loc_target", None)
                                    _reset_form_y_avisar("loc_acciones", msg_el)
                                    st.rerun()
                                else:
                                    st.error(msg_el)
                            if eb2.form_submit_button("Cancelar", use_container_width=True):
                                st.session_state.pop("edit_loc_target", None)
                                st.rerun()

                if st.session_state.get("del_loc_target") == l_nom:
                    with st.container(border=True):
                        if len(g_loc_total) > 0:
                            st.warning(f"La localidad **{l_nom}** tiene **{len(g_loc_total)} garita(s)** asociadas. Reasígnalas o elimínalas en el catálogo de Garitas más abajo antes de borrar esta localidad.")
                            if st.button("Entendido", key=f"btn_ok_warn_loc_{l_nom}"):
                                st.session_state.pop("del_loc_target", None)
                                st.rerun()
                        else:
                            st.warning(f"¿Seguro que deseas eliminar la localidad **{l_nom}**?")
                            dl1, dl2 = st.columns(2)
                            if dl1.button("🗑️ Confirmar borrado", key=f"btn_conf_del_loc_{l_nom}", type="primary", use_container_width=True):
                                ok_dl, msg_dl = eliminar_localidad(l_nom)
                                if ok_dl:
                                    st.session_state.pop("del_loc_target", None)
                                    _reset_form_y_avisar("loc_acciones", msg_dl)
                                    st.rerun()
                                else:
                                    st.error(msg_dl)
                            if dl2.button("Cancelar", key=f"btn_canc_del_loc_{l_nom}", use_container_width=True):
                                st.session_state.pop("del_loc_target", None)
                                st.rerun()

                if not g_loc_total.empty:
                    st.dataframe(
                        g_loc_total[["nombre", "empresa_nombre", "codigo_qr", "supervisor_nombre", "estado_servicio"]].rename(
                            columns={
                                "nombre": "Garita / Puesto",
                                "empresa_nombre": "Cliente",
                                "codigo_qr": "Código QR/NFC",
                                "supervisor_nombre": "Supervisor",
                                "estado_servicio": "Estado",
                            }
                        ),
                        use_container_width=True,
                        hide_index=True,
                    )

        st.divider()
        st.subheader("2. Catálogo de Garitas / Puestos Físicos (Ubicación, Geocerca GPS y QR)")
        st.caption(
            "Alta, edición física y geocerca GPS de cada puesto de vigilancia. "
            "Los **Clientes y Tarifas** se crean en **🧾 Clientes y Facturación** y la **Cobertura / Turnos** se ajusta en **🛰️ Control de Operaciones**."
        )
        _mostrar_aviso_form("form_adm_garita")

        if not puestos_df.empty:
            v_gar = puestos_df.copy()
            v_gar["Geocerca"] = v_gar.apply(
                lambda r: f"{float(r['latitud']):.5f}, {float(r['longitud']):.5f} (±{float(r['radio_metros']):.0f} m)",
                axis=1,
            )
            st.dataframe(
                v_gar[[
                    "localidad", "nombre", "empresa_nombre", "direccion",
                    "contacto_nombre", "codigo_qr", "Geocerca", "supervisor_nombre", "estado_servicio",
                ]].rename(columns={
                    "localidad": "Localidad",
                    "nombre": "Garita / Puesto",
                    "empresa_nombre": "Cliente",
                    "direccion": "Dirección",
                    "contacto_nombre": "Contacto",
                    "codigo_qr": "QR / NFC",
                    "supervisor_nombre": "Supervisor",
                    "estado_servicio": "Estado",
                }),
                use_container_width=True,
                hide_index=True,
            )

        if empresas_df.empty:
            st.warning("Primero debes registrar al menos un cliente en **🧾 Clientes y Facturación** antes de crear una garita.")
        else:
            ga_top1, ga_top2 = st.columns([2.2, 1.1], vertical_alignment="center")
            modo_gar = ga_top1.radio(
                "Acción sobre garita / puesto",
                ["➕ Nueva garita / puesto", "✏️ Editar garita existente"],
                horizontal=True,
                key="adm_garita_modo",
            )
            if permisos.get("clientes_facturacion", False):
                if ga_top2.button("🧾 Crear nuevo cliente", key="adm_btn_go_crm_cli", use_container_width=True):
                    st.session_state["modulo_key"] = "clientes_facturacion"
                    st.session_state["cf_subvista"] = "clientes"
                    st.rerun()

            gar_edit_obj = None
            gar_edit_id = None
            if modo_gar == "✏️ Editar garita existente" and not puestos_df.empty:
                gsel1, gsel2 = st.columns([2.6, 1.0], vertical_alignment="bottom")
                gar_edit_id = gsel1.selectbox(
                    "Selecciona la garita a editar",
                    puestos_df["id"].tolist(),
                    format_func=lambda x: (
                        f"[{puestos_df.loc[puestos_df['id'] == x, 'localidad'].values[0]}] "
                        f"{puestos_df.loc[puestos_df['id'] == x, 'nombre'].values[0]} — "
                        f"{puestos_df.loc[puestos_df['id'] == x, 'empresa_nombre'].values[0]}"
                    ),
                    key="adm_garita_edit_sel",
                )
                gar_edit_obj = puestos_df.loc[puestos_df["id"] == gar_edit_id].iloc[0]
                if gsel2.button("🗑️ Eliminar esta garita", key="adm_btn_del_gar_ask", use_container_width=True):
                    st.session_state["adm_del_gar_confirm"] = int(gar_edit_id)

                if st.session_state.get("adm_del_gar_confirm") == gar_edit_id:
                    with st.container(border=True):
                        conn_chk_g = get_connection()
                        n_f_gar = conn_chk_g.execute("SELECT COUNT(*) FROM fichajes WHERE puesto_id = ?", (int(gar_edit_id),)).fetchone()[0]
                        conn_chk_g.close()
                        st.warning(f"¿Seguro que deseas eliminar **{gar_edit_obj['nombre']}**? Fichajes históricos asociados: **{n_f_gar}**.")
                        forz_gar = st.checkbox("Eliminar también fichajes históricos de esta garita", value=False, key="adm_chk_forz_del_gar") if n_f_gar > 0 else False
                        gd1, gd2 = st.columns(2)
                        if gd1.button("Confirmar eliminación", key="adm_btn_del_gar_yes", type="primary", use_container_width=True):
                            ok_dg, msg_dg = eliminar_garita(int(gar_edit_id), forzar_historial=forz_gar)
                            if ok_dg:
                                st.session_state.pop("adm_del_gar_confirm", None)
                                _reset_form_y_avisar("form_adm_garita", msg_dg)
                                st.rerun()
                            else:
                                st.error(msg_dg)
                        if gd2.button("Cancelar", key="adm_btn_del_gar_no", use_container_width=True):
                            st.session_state.pop("adm_del_gar_confirm", None)
                            st.rerun()

            with st.container(border=True):
                _r_adm_gar = _form_rev("form_adm_garita")
                _gar_fkey = f"form_adm_garita_{gar_edit_id or 'new'}_{_r_adm_gar}"
                with st.form(_gar_fkey):
                    st.markdown("**1. Identificación, Cliente y Contacto**")
                    cli_ids_adm = empresas_df["id"].tolist()
                    idx_cli_adm = cli_ids_adm.index(int(gar_edit_obj["empresa_id"])) if (gar_edit_obj is not None and int(gar_edit_obj["empresa_id"]) in cli_ids_adm) else 0
                    locs_adm_f = locs_disp if locs_disp else ["General"]
                    idx_loc_adm = locs_adm_f.index(gar_edit_obj["localidad"]) if (gar_edit_obj is not None and gar_edit_obj["localidad"] in locs_adm_f) else 0

                    gc1, gc2, gc3 = st.columns([1.2, 1.35, 0.95])
                    g_cli_id = gc1.selectbox(
                        "Cliente registrado *",
                        cli_ids_adm,
                        index=idx_cli_adm,
                        format_func=lambda x: empresas_df.loc[empresas_df["id"] == x, "nombre"].values[0],
                    )
                    g_p_nom = gc2.text_input(
                        "Nombre de la garita / puesto *",
                        value=str(gar_edit_obj["nombre"]) if gar_edit_obj is not None else "",
                        placeholder="Ej. Garita Principal / Acceso Norte",
                    )
                    g_loc = gc3.selectbox("Localidad *", locs_adm_f, index=idx_loc_adm)

                    gc4, gc5, gc6 = st.columns([1.45, 1.0, 0.9])
                    g_dir = gc4.text_input(
                        "Dirección física *",
                        value=str(gar_edit_obj.get("direccion") or "") if gar_edit_obj is not None else "",
                        placeholder="Ej. Av. Abraham Lincoln #45, Santo Domingo",
                    )
                    g_cnom = gc5.text_input(
                        "Persona de contacto",
                        value=str(gar_edit_obj.get("contacto_nombre") or "") if gar_edit_obj is not None else "",
                        placeholder="Nombre y cargo",
                    )
                    g_ctel = gc6.text_input(
                        "Teléfono contacto",
                        value=str(gar_edit_obj.get("contacto_telefono") or "") if gar_edit_obj is not None else "",
                        placeholder="+1 809...",
                    )

                    sup_ids_a = [None] + [int(u["id"]) for u in supervisores_adm]
                    sup_map_a = {int(u["id"]): f"{u['nombre_completo']} ({u['rol']})" for u in supervisores_adm}
                    cur_sup_a = int(gar_edit_obj["supervisor_usuario_id"]) if (gar_edit_obj is not None and pd.notna(gar_edit_obj.get("supervisor_usuario_id"))) else None
                    idx_sup_a = sup_ids_a.index(cur_sup_a) if cur_sup_a in sup_ids_a else (1 if len(sup_ids_a) > 1 else 0)
                    idx_est_a = ESTADOS_SERVICIO_OPS.index(gar_edit_obj["estado_servicio"]) if (gar_edit_obj is not None and gar_edit_obj.get("estado_servicio") in ESTADOS_SERVICIO_OPS) else 0

                    gc7, gc8 = st.columns([1.4, 0.9])
                    g_sup_id = gc7.selectbox("Supervisor asignado", sup_ids_a, index=idx_sup_a, format_func=lambda x: "Sin asignar" if x is None else sup_map_a.get(x, f"ID {x}"))
                    g_est = gc8.selectbox("Estado", ESTADOS_SERVICIO_OPS, index=idx_est_a)

                    st.markdown("**2. Geocerca GPS y Código QR / NFC de Garita**")
                    gg1, gg2, gg3, gg4 = st.columns(4)
                    g_qr = gg1.text_input(
                        "Código QR / NFC *",
                        value=str(gar_edit_obj["codigo_qr"]) if gar_edit_obj is not None else f"QR-GAR-{len(puestos_df)+1:02d}",
                    )
                    g_lat = gg2.number_input(
                        "Latitud",
                        value=float(gar_edit_obj["latitud"]) if gar_edit_obj is not None else 18.486100,
                        format="%.6f",
                    )
                    g_lon = gg3.number_input(
                        "Longitud",
                        value=float(gar_edit_obj["longitud"]) if gar_edit_obj is not None else -69.931200,
                        format="%.6f",
                    )
                    g_rad = gg4.number_input(
                        "Radio geocerca (m)",
                        min_value=15.0,
                        max_value=1500.0,
                        value=float(gar_edit_obj["radio_metros"]) if gar_edit_obj is not None else 80.0,
                        step=10.0,
                    )

                    lbl_sub_gar = "💾 Guardar Cambios de la Garita" if gar_edit_id is not None else "➕ Crear Garita / Puesto"
                    if st.form_submit_button(lbl_sub_gar, type="primary", use_container_width=True):
                        ok_gg, msg_gg, _ = guardar_garita_catalogo(
                            puesto_id=gar_edit_id,
                            empresa_id=int(g_cli_id),
                            nombre_puesto=g_p_nom,
                            localidad=g_loc,
                            direccion=g_dir,
                            contacto_nombre=g_cnom,
                            contacto_telefono=g_ctel,
                            supervisor_usuario_id=g_sup_id,
                            estado_servicio=g_est,
                            codigo_qr=g_qr,
                            latitud=g_lat,
                            longitud=g_lon,
                            radio_metros=g_rad,
                        )
                        if ok_gg:
                            _reset_form_y_avisar("form_adm_garita", msg_gg)
                            st.rerun()
                        else:
                            st.error(msg_gg)

    # --------------------------------------------------------------------------
    # 2. USUARIOS REGISTRADOS (UNIFICADO PARA TODOS LOS ROLES) + HISTORIAL DE ACCESOS
    # --------------------------------------------------------------------------
    with tab_usr_hist:
        puede_ver_claves = bool(permisos.get("ver_claves_usuarios", es_admin))

        # 1. USUARIOS REGISTRADOS (diseño organizado y columnas aprovechadas)
        st.subheader("1. Usuarios Registrados")
        with st.container(border=True):
            top_u1, top_u2 = st.columns([1.8, 1.2], vertical_alignment="center")
            top_u1.markdown(f"📌 **Total registrados:** `{len(usuarios_lista)}` usuario(s)")
            mostrar_claves_ui = False
            if puede_ver_claves:
                mostrar_claves_ui = top_u2.checkbox(
                    "👁️ Mostrar contraseñas asignadas",
                    value=True,
                    key="chk_mostrar_claves_usr",
                )

            st.markdown(
                "<div class='users-legend'>"
                "<span><b>Guía rápida:</b></span>"
                "<span>✏️ Editar cuenta</span>"
                "<span>⛔ Desactivar / ✅ Activar</span>"
                "<span>🗑️ Borrar cuenta</span>"
                "</div>",
                unsafe_allow_html=True,
            )

            filtro_u = st.text_input(
                "Filtrar usuarios",
                placeholder="Buscar por usuario, nombre, rol o localidad...",
                key="filtro_usr_panel",
            )
            usuarios_filtrados = usuarios_lista
            if filtro_u.strip():
                fq = filtro_u.strip().lower()
                usuarios_filtrados = [
                    u for u in usuarios_lista
                    if fq in (u["username"] or "").lower()
                    or fq in (u["nombre_completo"] or "").lower()
                    or fq in (u["rol"] or "").lower()
                    or fq in (u["localidad_asignada"] or "").lower()
                    or fq in (u.get("codigo_empleado") or "").lower()
                ]

            st.markdown("<div class='compact-admin-table'></div>", unsafe_allow_html=True)

            if puede_ver_claves:
                col_widths_u = [1.05, 1.75, 0.72, 1.05, 1.38, 1.15, 1.95]
                headers = ["Usuario", "Nombre", "Código", "Localidad", "Rol", "🔑 Clave", "Acciones"]
            else:
                col_widths_u = [1.15, 2.05, 0.82, 1.20, 1.48, 2.00]
                headers = ["Usuario", "Nombre", "Código", "Localidad", "Rol", "Acciones"]

            h_cols = st.columns(col_widths_u, gap="small")
            for hc, htxt in zip(h_cols, headers):
                hc.markdown(f"<div class='u-header'>{htxt}</div>", unsafe_allow_html=True)
            st.markdown(
                "<hr style='margin:0.3rem 0 0.45rem 0; border:none; border-top:1.5px solid #dbe4ee;'>",
                unsafe_allow_html=True,
            )

            for idx_u, u in enumerate(usuarios_filtrados):
                uid_row = int(u["id"])
                es_cuenta_propia = (uid_row == int(usuario_actual["id"]))
                puede_gestionar_fila = es_admin or (u["rol"] != "ADMIN")

                if puede_ver_claves:
                    c_u_id, c_u_nom, c_u_cod, c_u_loc, c_u_rol, c_u_pwd, c_u_act = st.columns(
                        col_widths_u, gap="small", vertical_alignment="center"
                    )
                else:
                    c_u_id, c_u_nom, c_u_cod, c_u_loc, c_u_rol, c_u_act = st.columns(
                        col_widths_u, gap="small", vertical_alignment="center"
                    )
                    c_u_pwd = None

                c_u_id.markdown(f"<span class='u-nowrap'><code>{u['username']}</code></span>", unsafe_allow_html=True)
                c_u_nom.markdown(f"**{u['nombre_completo']}**")
                c_u_cod.markdown(f"<span class='u-nowrap' style='color:#64748b;'>{u.get('codigo_empleado') or 'Sin cód.'}</span>", unsafe_allow_html=True)
                zona_u = "Global" if u["localidad_asignada"].lower() == "todas" else u["localidad_asignada"]
                c_u_loc.markdown(f"<span class='u-nowrap' style='color:#475569;'>{zona_u}</span>", unsafe_allow_html=True)

                rol_etq = {
                    "ADMIN": "👑 Principal",
                    "ADMIN_INTERNO": "🧭 Admin Int.",
                    "CONTABLE": "💼 Contadora",
                    "SUPERVISOR": "🛡️ Supervisor",
                    "EMPLEADO": "🦺 Vigilante",
                }.get(u["rol"], u["rol"])
                estado_ico = "🟢" if u["activo"] else "🔴"
                c_u_rol.markdown(f"<span class='u-nowrap'>{estado_ico} {rol_etq}</span>", unsafe_allow_html=True)

                if c_u_pwd is not None:
                    pwd_vis = (u.get("password_visible") or "").strip()
                    if pwd_vis:
                        if mostrar_claves_ui:
                            c_u_pwd.markdown(f"<span class='u-nowrap'><code>{pwd_vis}</code></span>", unsafe_allow_html=True)
                        else:
                            c_u_pwd.markdown("<span class='u-nowrap' style='color:#64748b;'>••••••••</span>", unsafe_allow_html=True)
                    else:
                        c_u_pwd.markdown(
                            "<span class='u-nowrap' style='color:#94a3b8; font-size:0.82rem;' title='Actualiza la contraseña abajo para registrarla'>Pendiente*</span>",
                            unsafe_allow_html=True,
                        )

                b_ed, b_tog, b_del = c_u_act.columns(3, gap="small")
                if puede_gestionar_fila:
                    if b_ed.button("✏️", key=f"btn_ed_u_{uid_row}", help=f"Editar cuenta @{u['username']}", use_container_width=True):
                        st.session_state["edit_usr_id"] = uid_row
                        st.session_state.pop("del_usr_id", None)
                        st.session_state[f"edit_u_nom_{uid_row}"] = str(u["nombre_completo"])
                        st.session_state[f"edit_u_usr_{uid_row}"] = (
                            str(u["username"])
                            if str(u["username"]).strip().lower() == "admin"
                            else generar_username_sugerido(str(u["nombre_completo"]))
                        )
                else:
                    b_ed.markdown("<div style='text-align:center;'>🔒</div>", unsafe_allow_html=True)

                if not es_cuenta_propia and puede_gestionar_fila:
                    nuevo_est_u = not bool(u["activo"])
                    ico_tog = "✅" if nuevo_est_u else "⛔"
                    tip_tog = f"Activar @{u['username']}" if nuevo_est_u else f"Desactivar @{u['username']}"
                    if b_tog.button(ico_tog, key=f"btn_est_u_{uid_row}", help=tip_tog, use_container_width=True):
                        actualizar_estado_usuario(uid_row, nuevo_est_u)
                        st.rerun()
                    if b_del.button("🗑️", key=f"btn_del_u_{uid_row}", help=f"Eliminar permanentemente @{u['username']}", use_container_width=True):
                        st.session_state["del_usr_id"] = uid_row
                        st.session_state.pop("edit_usr_id", None)
                elif es_cuenta_propia:
                    b_tog.markdown("<div style='text-align:center;'>🔒</div>", unsafe_allow_html=True)
                    b_del.markdown("<div style='text-align:center; color:#64748b; font-size:0.82rem;'>Tú</div>", unsafe_allow_html=True)

                # Formulario inline para editar usuario (autogeneración automática y bloqueada del login)
                if st.session_state.get("edit_usr_id") == uid_row:
                    with st.container(border=True):
                        st.markdown(f"**✏️ Editar cuenta `@{u['username']}`**")
                        es_admin_principal = (str(u["username"]).strip().lower() == "admin")
                        key_nom_ed = f"edit_u_nom_{uid_row}"
                        key_usr_ed = f"edit_u_usr_{uid_row}"

                        if key_nom_ed not in st.session_state:
                            st.session_state[key_nom_ed] = str(u["nombre_completo"])
                        if key_usr_ed not in st.session_state:
                            st.session_state[key_usr_ed] = (
                                str(u["username"])
                                if es_admin_principal
                                else generar_username_sugerido(st.session_state[key_nom_ed])
                            )

                        def _on_edit_nombre_change(kn=key_nom_ed, ku=key_usr_ed, fijo_admin=es_admin_principal):
                            if not fijo_admin:
                                st.session_state[ku] = generar_username_sugerido(st.session_state.get(kn, ""))

                        roles_disp_ed = ["EMPLEADO", "CONTABLE", "SUPERVISOR", "ADMIN_INTERNO", "ADMIN"] if es_admin else ["EMPLEADO", "CONTABLE", "SUPERVISOR", "ADMIN_INTERNO"]
                        idx_rol_ed = roles_disp_ed.index(u["rol"]) if u["rol"] in roles_disp_ed else 0
                        locs_ed = ["Todas"] + locs_disp
                        if u["localidad_asignada"] not in locs_ed:
                            locs_ed.append(u["localidad_asignada"])
                        idx_loc_ed = locs_ed.index(u["localidad_asignada"])
                        emp_opts_ed = [None] + empleados_df["id"].tolist()
                        emp_act_val = int(u["empleado_id"]) if u.get("empleado_id") is not None else None
                        idx_emp_ed = emp_opts_ed.index(emp_act_val) if emp_act_val in emp_opts_ed else 0

                        eu1, eu2 = st.columns(2)
                        e_u_nom = eu1.text_input(
                            "Nombre completo *",
                            key=key_nom_ed,
                            on_change=_on_edit_nombre_change,
                            placeholder="Ej. Carlos Mendoza",
                        )
                        e_u_user_auto = (
                            str(u["username"])
                            if es_admin_principal
                            else generar_username_sugerido(e_u_nom)
                        )
                        st.session_state[key_usr_ed] = e_u_user_auto
                        eu2.text_input(
                            "Usuario (login) *",
                            key=key_usr_ed,
                            disabled=True,
                            help=(
                                "El usuario principal 'admin' se mantiene fijo."
                                if es_admin_principal
                                else "Generado automáticamente: inicial del nombre en mayúscula + punto + primer apellido (ej. C.Mendoza)."
                            ),
                        )

                        eu3, eu4 = st.columns(2)
                        e_u_rol = eu3.selectbox(
                            "Rol en el portal",
                            roles_disp_ed,
                            index=idx_rol_ed,
                            disabled=es_cuenta_propia,
                            key=f"edit_u_rol_{uid_row}",
                        )
                        e_u_loc = eu4.selectbox(
                            "Localidad asignada",
                            locs_ed,
                            index=idx_loc_ed,
                            key=f"edit_u_loc_{uid_row}",
                        )

                        e_u_emp = st.selectbox(
                            "Vincular a perfil de vigilante (obligatorio para EMPLEADO)",
                            emp_opts_ed,
                            index=idx_emp_ed,
                            format_func=lambda x: "— Sin vincular —" if x is None else (
                                f"{empleados_df.loc[empleados_df['id'] == x, 'codigo'].values[0]} — "
                                f"{empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}"
                            ),
                            key=f"edit_u_emp_{uid_row}",
                        )
                        reset_perm_rol = st.checkbox(
                            "Aplicar plantilla de permisos por defecto del rol seleccionado",
                            value=False,
                            key=f"edit_u_rst_{uid_row}",
                        )

                        eub1, eub2 = st.columns(2)
                        if eub1.button("💾 Guardar cambios", key=f"btn_save_ed_u_{uid_row}", type="primary", use_container_width=True):
                            rol_final_ed = u["rol"] if es_cuenta_propia else e_u_rol
                            ok_eu, msg_eu = editar_usuario(
                                user_id=uid_row,
                                username=e_u_user_auto,
                                nombre_completo=e_u_nom,
                                rol=rol_final_ed,
                                empleado_id=e_u_emp,
                                localidad_asignada=e_u_loc,
                                actualizar_plantilla_permisos=reset_perm_rol,
                            )
                            if ok_eu:
                                st.session_state.pop("edit_usr_id", None)
                                st.session_state.pop(key_nom_ed, None)
                                st.session_state.pop(key_usr_ed, None)
                                st.success(msg_eu)
                                st.rerun()
                            else:
                                st.error(msg_eu)
                        if eub2.button("Cancelar", key=f"btn_canc_ed_u_{uid_row}", use_container_width=True):
                            st.session_state.pop("edit_usr_id", None)
                            st.session_state.pop(key_nom_ed, None)
                            st.session_state.pop(key_usr_ed, None)
                            st.rerun()

                # Confirmación inline para borrar usuario permanentemente
                if st.session_state.get("del_usr_id") == uid_row:
                    with st.container(border=True):
                        st.warning(
                            f"⚠️ ¿Seguro que deseas eliminar permanentemente el usuario **@{u['username']}** "
                            f"({u['nombre_completo']})? El historial de accesos se conservará para auditoría."
                        )
                        du1, du2 = st.columns(2)
                        if du1.button("🗑️ Confirmar eliminación", key=f"btn_conf_del_u_{uid_row}", type="primary", use_container_width=True):
                            ok_du, msg_du = eliminar_usuario(uid_row, actor_user_id=usuario_actual["id"])
                            if ok_du:
                                st.session_state.pop("del_usr_id", None)
                                st.success(msg_du)
                                st.rerun()
                            else:
                                st.error(msg_du)
                        if du2.button("Cancelar", key=f"btn_canc_del_u_{uid_row}", use_container_width=True):
                            st.session_state.pop("del_usr_id", None)
                            st.rerun()

                if idx_u < len(usuarios_filtrados) - 1:
                    st.markdown(
                        "<hr style='margin:0.2rem 0; border:none; border-top:1px solid #f1f5f9;'>",
                        unsafe_allow_html=True,
                    )

        # 2. ACTUALIZAR CONTRASEÑA (DEL ADMINISTRADOR PRINCIPAL Y DE CUALQUIER USUARIO)
        st.subheader("2. Actualizar Contraseña (Propia o de Usuarios)")
        with st.container(border=True):
            col_pwd_mi, col_pwd_otros = st.columns(2, gap="large")

            with col_pwd_mi:
                st.markdown(f"**🔐 Cambiar mi contraseña (`@{usuario_actual['username']}`)**")
                _mostrar_aviso_form("form_mi_password")
                _r_mp = _form_rev("form_mi_password")
                with st.form(f"form_mi_password_{_r_mp}"):
                    mi_nueva_pwd = st.text_input("Nueva contraseña (mín. 4 caracteres)", type="password", key=f"mi_pwd_1_{_r_mp}")
                    mi_conf_pwd = st.text_input("Confirmar nueva contraseña", type="password", key=f"mi_pwd_2_{_r_mp}")
                    if st.form_submit_button("🔑 Actualizar mi contraseña", type="primary", use_container_width=True):
                        if mi_nueva_pwd != mi_conf_pwd:
                            st.error("Las contraseñas no coinciden.")
                        else:
                            ok_mp, msg_mp = cambiar_password_usuario(usuario_actual["id"], mi_nueva_pwd)
                            if ok_mp:
                                _reset_form_y_avisar("form_mi_password", "Tu contraseña se actualizó correctamente.", "🔑")
                                st.rerun()
                            else:
                                st.error(msg_mp)

            with col_pwd_otros:
                st.markdown("**🛠️ Cambiar contraseña de cualquier usuario**")
                _mostrar_aviso_form("form_reset_pwd_usuario")
                usuarios_editables_pwd = (
                    usuarios_lista
                    if es_admin
                    else [u for u in usuarios_lista if u["rol"] != "ADMIN"]
                )
                if not usuarios_editables_pwd:
                    st.info("No hay cuentas disponibles para modificar.")
                else:
                    _r_pu = _form_rev("form_reset_pwd_usuario")
                    with st.form(f"form_reset_pwd_usuario_{_r_pu}"):
                        u_pwd_id = st.selectbox(
                            "Usuario",
                            [u["id"] for u in usuarios_editables_pwd],
                            format_func=lambda uid: next(
                                f"{u['username']} — {u['nombre_completo']} ({u['rol']})"
                                for u in usuarios_editables_pwd if u["id"] == uid
                            ),
                            key=f"sel_usr_pwd_reset_{_r_pu}",
                        )
                        nueva_pwd_u = st.text_input("Nueva contraseña asignada", type="password", key=f"pwd_reset_otro_{_r_pu}")
                        if st.form_submit_button("🔄 Actualizar contraseña del usuario", use_container_width=True):
                            ok_pu, msg_pu = cambiar_password_usuario(u_pwd_id, nueva_pwd_u)
                            if ok_pu:
                                _reset_form_y_avisar("form_reset_pwd_usuario", msg_pu, "🔄")
                                st.rerun()
                            else:
                                st.error(msg_pu)

        # 3. CREAR NUEVO USUARIO
        st.subheader("3. Crear Nuevo Usuario")
        _mostrar_aviso_form("crear_nuevo_usuario")
        if st.session_state.pop("_reset_crear_usuario", False):
            st.session_state["u_nombre_input"] = ""
            st.session_state["u_username_input"] = ""
            st.session_state["u_pass_input"] = ""
            for _ku in ("u_rol_input", "u_loc_input", "u_emp_input"):
                st.session_state.pop(_ku, None)

        with st.container(border=True):
            def _on_nombre_change():
                st.session_state["u_username_input"] = generar_username_sugerido(st.session_state.get("u_nombre_input", ""))

            cu1, cu2 = st.columns(2)
            u_nombre = cu1.text_input("Nombre completo", key="u_nombre_input", on_change=_on_nombre_change, placeholder="Ej. Carlos Jimenez")
            u_username = cu2.text_input("Nombre de usuario (login)", key="u_username_input", disabled=True, help="Generado automáticamente (ej. C.Perez).")

            cu3, cu4 = st.columns(2)
            u_pass = cu3.text_input("Contraseña inicial", type="password", key="u_pass_input")
            u_rol = cu4.selectbox("Rol en el portal", ["EMPLEADO", "CONTABLE", "SUPERVISOR", "ADMIN_INTERNO", "ADMIN"], key="u_rol_input")

            cu5, cu6 = st.columns(2)
            u_loc = cu5.selectbox("Localidad asignada", ["Todas"] + locs_disp, key="u_loc_input")
            emp_opciones = [None] + empleados_df["id"].tolist()
            u_emp_id = cu6.selectbox(
                "Vincular a perfil de vigilante (obligatorio para rol EMPLEADO)",
                emp_opciones,
                format_func=lambda x: "— Sin vincular —" if x is None else (
                    f"{empleados_df.loc[empleados_df['id'] == x, 'codigo'].values[0]} — "
                    f"{empleados_df.loc[empleados_df['id'] == x, 'nombre'].values[0]}"
                ),
                key="u_emp_input",
            )

            perm_custom_nuevo = None
            if u_rol == "ADMIN_INTERNO":
                with st.expander("🎛️ Personalizar permisos iniciales de este Administrador Interno (opcional)", expanded=False):
                    st.caption("Si no cambias nada, se asigna la plantilla operativa de Administrador Interno y podrás ajustarla en **Permisos por Sección**.")
                    p_ai_1, p_ai_2 = st.columns(2)
                    perm_custom_nuevo = {}
                    _def_ai = dict(PERMISOS_POR_DEFECTO.get("SUPERVISOR", {}))
                    _def_ai["clientes_facturacion"] = True
                    for idx_k, (sk, sm) in enumerate(SECCIONES_PORTAL.items()):
                        col_d = p_ai_1 if idx_k % 2 == 0 else p_ai_2
                        perm_custom_nuevo[sk] = col_d.checkbox(
                            sm["label"],
                            value=bool(_def_ai.get(sk, False)),
                            key=f"u_new_ai_perm_{sk}",
                        )

            if st.button("➕ Crear usuario", type="primary", use_container_width=True):
                if u_rol == "EMPLEADO" and u_emp_id is None:
                    st.error("Para el rol EMPLEADO debes vincular un perfil de vigilante.")
                else:
                    ok, msg = crear_usuario(
                        username=u_username,
                        password=u_pass,
                        nombre_completo=u_nombre,
                        rol=u_rol,
                        empleado_id=u_emp_id,
                        localidad_asignada=u_loc,
                        permisos=perm_custom_nuevo,
                    )
                    if ok:
                        st.session_state["_reset_crear_usuario"] = True
                        _reset_form_y_avisar("crear_nuevo_usuario", msg)
                        st.rerun()
                    else:
                        st.error(msg)

        # 4. HISTORIAL DE ACCESOS
        st.subheader("4. Historial de Accesos (Auditoría)")
        with st.container(border=True):
            if not historial_lista:
                st.info("Aún no hay accesos registrados en la auditoría.")
            else:
                df_hist = pd.DataFrame(historial_lista)
                st.dataframe(df_hist, use_container_width=True, hide_index=True)

    # --------------------------------------------------------------------------
    # 4. PERMISOS POR SECCIÓN
    # --------------------------------------------------------------------------
    with tab_perm:
        st.subheader("Habilitar o restringir secciones del portal por usuario")
        st.caption("Incluye acceso a secciones, administración interna, finanzas y visualización de contraseñas.")
        usr_sel_id = st.selectbox(
            "Selecciona el usuario a configurar",
            [u["id"] for u in usuarios_lista],
            format_func=lambda uid: next(
                f"{u['username']} — {u['nombre_completo']} ({u['rol']} | {u['localidad_asignada']})"
                for u in usuarios_lista if u["id"] == uid
            ),
        )
        usr_obj = next(u for u in usuarios_lista if u["id"] == usr_sel_id)
        perm_actual = usr_obj["permisos"]
        with st.form(f"form_permisos_{usr_sel_id}"):
            st.markdown(f"Permisos activos para **`{usr_obj['username']}`** (`{usr_obj['rol']}`):")
            nuevos_permisos = {}
            c_left, c_right = st.columns(2)
            for idx, (sec_key, sec_meta) in enumerate(SECCIONES_PORTAL.items()):
                col_dest = c_left if idx % 2 == 0 else c_right
                bloqueado = (usr_obj["rol"] == "ADMIN" and sec_key == "usuarios_permisos")
                nuevos_permisos[sec_key] = col_dest.checkbox(
                    sec_meta["label"],
                    value=perm_actual.get(sec_key, False),
                    help=sec_meta["desc"],
                    disabled=bloqueado,
                    key=f"chk_{usr_sel_id}_{sec_key}",
                )
            b1, b2 = st.columns(2)
            guardar_p = b1.form_submit_button("💾 Guardar permisos personalizados", type="primary", use_container_width=True)
            restaurar_p = b2.form_submit_button("↩️ Restaurar plantilla por rol", use_container_width=True)
            if guardar_p:
                actualizar_permisos_usuario(usr_sel_id, nuevos_permisos)
                st.success(f"Permisos actualizados para '{usr_obj['username']}'.")
                st.rerun()
            elif restaurar_p:
                actualizar_permisos_usuario(usr_sel_id, dict(PERMISOS_POR_DEFECTO.get("SUPERVISOR" if usr_obj["rol"] == "ADMIN_INTERNO" else usr_obj["rol"], PERMISOS_POR_DEFECTO["EMPLEADO"])))
                st.success("Plantilla por defecto restaurada.")
                st.rerun()


    # --------------------------------------------------------------------------
    # 5. CONFIGURACIÓN GENERAL (ALERTAS, VERIFICACIÓN EN CAMPO Y RESUMEN CONTABLE)
    # --------------------------------------------------------------------------
    with tab_cfg_gen:
        st.subheader("⚙️ Configuración General del Portal")
        st.caption(
            "Configura las integraciones de alertas y reglas de verificación en campo. "
            "Las monedas y parámetros de nómina se gestionan en Finanzas y Contabilidad → Nómina (accesible para Contabilidad y Administración)."
        )

        with st.container(border=True):
            st.markdown("**🔔 Alertas y Verificación en Campo**")
            with st.form("form_cfg_op_admin"):
                adm_tg_tok = st.text_input(
                    "Token Bot Telegram (para notificaciones disciplinarias, geocerca y alertas de ausencia)",
                    value=telegram_token,
                    type="password",
                    placeholder="Opcional: 123456:ABC-DEF...",
                )
                c_op1, c_op2 = st.columns(2)
                adm_tg_chat = c_op1.text_input(
                    "Telegram Chat ID del Supervisor / Admin (alertas automáticas de ausencia)",
                    value=telegram_chat_alertas,
                    placeholder="Ej. 123456789 o -100123456789",
                )
                adm_tol_aus = c_op2.number_input(
                    "Tolerancia por defecto para alerta automática de ausencia (min)",
                    min_value=1,
                    max_value=180,
                    value=int(tolerancia_ausencia_min),
                    step=5,
                )
                adm_hab_desc = st.toggle(
                    "☕ Activar registro de descansos / pausas en Control de Asistencia y Ponche",
                    value=habilitar_descansos,
                    help="Actívalo cuando decidas poner en funcionamiento las pausas. Mientras esté desactivado, el botón Pausa permanecerá oculto.",
                )
                adm_selfie_req = st.checkbox(
                    "Exigir selfie obligatoria al registrar entrada en Asistencia y Ponche",
                    value=exigir_selfie,
                )
                if st.form_submit_button("💾 Guardar configuración operativa", type="primary", use_container_width=True):
                    guardar_config_operacion(
                        adm_tg_tok,
                        adm_selfie_req,
                        habilitar_descansos=adm_hab_desc,
                        tolerancia_ausencia_min=int(adm_tol_aus),
                        telegram_chat_alertas=adm_tg_chat,
                    )
                    st.success("Configuración operativa guardada permanentemente.")
                    st.rerun()

        with st.container(border=True):
            st.markdown("**💱 Resumen de Monedas y Parámetros de Nómina Activos**")
            c_rc1, c_rc2, c_rc3 = st.columns(3)
            c_rc1.metric("Moneda Principal", f"{moneda_cod} ({moneda_sim})")
            c_rc2.metric(
                "Segunda Moneda",
                f"{moneda_sec_cod} ({moneda_sec_sim})" if moneda_sec_activa else "Desactivada",
                f"1 {moneda_sec_cod} = {tasa_sec_a_prin:,.2f} {moneda_cod}" if moneda_sec_activa else None,
            )
            c_rc3.metric("Jornada / Extra / Noche", f"{jornada_std:.0f}h · {factor_extra:.2f}× · +{plus_noche*100:.0f}%")
            if permisos.get("finanzas_contabilidad", False):
                if st.button("💼 Ir a Nómina para editar Monedas y Parámetros", key="btn_go_nom_cfg", use_container_width=True):
                    st.session_state["modulo_key"] = "finanzas_contabilidad"
                    st.rerun()
